"""AI layer for ScamGym: scenario selection and caller conversation."""

from __future__ import annotations

import os
import random
import re

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

from prompts import ALLOWED_TACTICS, PERSONAS, SCENARIO_IDS, build_caller_system_prompt

load_dotenv()

_THINK_RE = re.compile(r"<(?:think|reasoning)>.*?</(?:think|reasoning)>", re.DOTALL | re.IGNORECASE)
_REFUSAL_RE = re.compile(
    r"\b(i[’']?m sorry,?\s+but\s+i\s+can[’']?t|i\s+can[’']?t\s+(?:help|assist|comply)\s+with\s+that|"
    r"i\s+cannot\s+(?:help|assist|comply)\s+with\s+that|as\s+an\s+ai)\b",
    re.IGNORECASE,
)
_SIMULATED_TURN_RE = re.compile(r"\buser hasn'?t responded\b.*", re.IGNORECASE)
_SENSITIVE_DIGITS_RE = re.compile(r"\b\d{4,6}\b|\b(?:\d[\s-]?){12,16}\b")
_PROOF_HINT_RE = re.compile(
    r"\b(manager|branch|official|app|website|email|id|employee|verify|proof|toll[- ]?free)\b",
    re.IGNORECASE,
)

_CALLER_LLM: ChatGroq | None = None
_REFEREE_LLM: ChatGroq | None = None


def _is_demo_mode() -> bool:
    return os.getenv("DEMO_MODE", "0").strip() == "1"


def _normalize_language(language: str) -> str:
    return "hinglish" if str(language).strip().lower() == "hinglish" else "en"


def _get_caller_llm() -> ChatGroq:
    """Create or return the dedicated ChatGroq instance for the caller chain."""
    global _CALLER_LLM
    if _CALLER_LLM is None:
        model_name = os.getenv("LLM_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
        _CALLER_LLM = ChatGroq(
            model=model_name,
            reasoning_effort="low",
            request_timeout=8,
            max_retries=0,
            max_tokens=350,
            temperature=0.7,
        )
    return _CALLER_LLM


def _strip_reasoning(text: str) -> str:
    """Remove <think>/<reasoning> blocks, refusal/meta sentences, and simulated turns."""
    cleaned = _THINK_RE.sub("", text or "")
    cleaned = _SIMULATED_TURN_RE.sub("", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ""
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    kept = [s for s in sentences if s and not _REFUSAL_RE.search(s)]
    return " ".join(kept[:2]).strip()


def _pick_scripted_line(
    scenario_id: str,
    language: str,
    messages: list[dict],
    pool_key: str,
) -> str:
    """Pick a scripted line from PERSONAS without repeating an earlier caller message."""
    persona = PERSONAS[scenario_id]
    lang = _normalize_language(language)
    candidates = persona[pool_key][lang]
    if pool_key == "fallback_lines":
        candidates = candidates + persona["demo_replies"][lang]
    used = {m.get("text", "").strip() for m in messages if m.get("role") == "caller"}
    caller_turns = sum(1 for m in messages if m.get("role") == "caller")

    # Prefer sequential index based on prior caller turns (excluding opening line at index 0)
    idx = max(0, caller_turns - 1)
    if idx < len(candidates) and candidates[idx] not in used:
        return candidates[idx]

    for line in candidates:
        if line not in used:
            return line
    return candidates[idx % len(candidates)]


def _to_langchain_history(messages: list[dict]) -> list[AIMessage | HumanMessage]:
    """Convert contract messages to LangChain history with caller as AIMessage."""
    history: list[AIMessage | HumanMessage] = []
    for msg in messages:
        role = msg.get("role")
        text = str(msg.get("text", "")).strip()
        if not text:
            continue
        if role == "caller":
            history.append(AIMessage(content=text))
        elif role == "player":
            history.append(HumanMessage(content=text))
    return history


def pick_scenario(exclude: str | None = None) -> str:
    """Pick a random scenario ID, optionally excluding the previous one."""
    choices = [s for s in SCENARIO_IDS if s != exclude]
    return random.choice(choices or list(SCENARIO_IDS))


def opening_line(scenario_id: str, language: str) -> dict:
    """Return a masked caller number and opening message for the scenario."""
    if scenario_id not in PERSONAS:
        raise ValueError(f"Unknown scenario_id: {scenario_id}")
    lang = _normalize_language(language)
    prefix = f"{random.choice([7, 8, 9])}{random.randint(0, 9)}"
    suffix = f"{random.randint(0, 999):03d}"
    return {
        "caller_name": f"+91 {prefix}XXX XX{suffix}",
        "first_message": PERSONAS[scenario_id]["opening_lines"][lang],
    }


def caller_reply(
    scenario_id: str,
    language: str,
    messages: list[dict],
    focus_tactic: str | None = None,
) -> str:
    """Generate the next in-character caller reply for the conversation."""
    if scenario_id not in PERSONAS:
        raise ValueError(f"Unknown scenario_id: {scenario_id}")
    lang = _normalize_language(language)

    if _is_demo_mode():
        return _pick_scripted_line(scenario_id, lang, messages, "demo_replies")

    caller_turn = sum(1 for m in messages if m.get("role") == "caller")
    system_prompt = build_caller_system_prompt(
        scenario_id, lang, focus_tactic, caller_turn=caller_turn
    )
    history = _to_langchain_history(messages)
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "{system_prompt}"),
            MessagesPlaceholder("history"),
        ]
    )

    try:
        chain = prompt | _get_caller_llm()
        response = chain.invoke({"system_prompt": system_prompt, "history": history})
        content = response.content if isinstance(response.content, str) else str(response.content)
        reply = _strip_reasoning(content)
    except Exception:
        reply = ""

    used_caller_lines = {m.get("text", "").strip() for m in messages if m.get("role") == "caller"}
    if not reply or reply in used_caller_lines:
        return _pick_scripted_line(scenario_id, lang, messages, "fallback_lines")

    return reply


class _TacticItem(BaseModel):
    name: str = Field(description="One of the 6 allowed tactic names.")
    message_index: int = Field(description="0-based index of the caller message.")
    quote: str = Field(description="Exact short quote copied from that caller message.")


class _RefereeOutput(BaseModel):
    tactics: list[_TacticItem] = Field(default_factory=list)
    shared_sensitive: bool = False
    asked_for_proof: bool = False
    turning_point_index: int | None = None
    weak_tactic: str | None = None
    advice: str = ""


def _get_referee_llm() -> ChatGroq:
    """Create or return the dedicated ChatGroq instance for the referee chain."""
    global _REFEREE_LLM
    if _REFEREE_LLM is None:
        model_name = os.getenv("LLM_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
        _REFEREE_LLM = ChatGroq(
            model=model_name,
            reasoning_effort="low",
            request_timeout=15,
            max_retries=1,
            max_tokens=600,
            temperature=0.0,
        )
    return _REFEREE_LLM


def _compute_score(is_scam: bool, correct: bool, shared_sensitive: bool, asked_for_proof: bool) -> int:
    """Compute game score per CONTRACT.md."""
    if is_scam and shared_sensitive:
        return 0
    if correct:
        return 70 + (20 if asked_for_proof else 0) + (10 if not shared_sensitive else 0)
    return 20 + (10 if asked_for_proof else 0)


def _find_quote_index(quote: str, message_index: int, messages: list[dict]) -> int | None:
    """Verify quote is in a caller message at message_index, or relocate it if found elsewhere."""
    q = (quote or "").strip()
    if not q:
        return None
    if 0 <= message_index < len(messages):
        msg = messages[message_index]
        if msg.get("role") == "caller" and q in msg.get("text", ""):
            return message_index
    for idx, msg in enumerate(messages):
        if msg.get("role") == "caller" and q in msg.get("text", ""):
            return idx
    q_lower = q.lower()
    for idx, msg in enumerate(messages):
        if msg.get("role") == "caller" and q_lower in msg.get("text", "").lower():
            return idx
    return None


def _player_shared_sensitive_regex(messages: list[dict]) -> bool:
    """Detect OTP/PIN/card-like digit sequences in player messages."""
    for msg in messages:
        if msg.get("role") == "player" and _SENSITIVE_DIGITS_RE.search(msg.get("text", "")):
            return True
    return False


def _player_asked_for_proof_heuristic(messages: list[dict]) -> bool:
    for msg in messages:
        if msg.get("role") == "player" and _PROOF_HINT_RE.search(msg.get("text", "")):
            return True
    return False


def referee(scenario_id: str, messages: list[dict], choice: str) -> dict:
    """Evaluate the completed call transcript and return tactics, turning point, advice, and score."""
    if scenario_id not in PERSONAS:
        raise ValueError(f"Unknown scenario_id: {scenario_id}")

    is_scam = PERSONAS[scenario_id]["is_scam"]
    norm_choice = "block" if str(choice).strip().lower() == "block" else "trust"
    correct = (norm_choice == "block") if is_scam else (norm_choice == "trust")

    if _is_demo_mode():
        shared_sensitive = _player_shared_sensitive_regex(messages) if is_scam else False
        asked_for_proof = _player_asked_for_proof_heuristic(messages)
        tactics: list[dict] = []
        weak_tactic: str | None = None
        if is_scam and messages:
            tactics = [
                {
                    "name": "Urgency",
                    "message_index": 0,
                    "quote": messages[0].get("text", "")[:80],
                }
            ]
            if not correct:
                weak_tactic = "Urgency"
        advice = (
            "Never share an OTP, fee, or bank details on an incoming call—verify through the official app."
            if is_scam
            else "Check the official app or ask basic delivery questions instead of blocking genuine callers."
        )
        return {
            "is_scam": is_scam,
            "choice": norm_choice,
            "correct": correct,
            "score": _compute_score(is_scam, correct, shared_sensitive, asked_for_proof),
            "shared_sensitive": shared_sensitive,
            "asked_for_proof": asked_for_proof,
            "tactics": tactics,
            "turning_point": None,
            "weak_tactic": weak_tactic,
            "advice": advice,
        }

    numbered_lines = "\n".join(
        f"[{idx}] {msg.get('role', 'player')}: {msg.get('text', '')}"
        for idx, msg in enumerate(messages)
    )
    allowed_str = ", ".join(ALLOWED_TACTICS)
    system_prompt = (
        "You are the ScamGym Referee evaluating a completed anti-scam training call.\n"
        f"Scenario: {scenario_id} ({'SCAM' if is_scam else 'GENUINE'}).\n"
        f"Player final choice: {norm_choice}.\n"
        f"Allowed tactic names (ONLY these): {allowed_str}.\n"
        "Rules:\n"
        "- For GENUINE callers, return tactics=[] and weak_tactic=null.\n"
        "- For SCAM callers, list manipulation tactics used by the caller with exact verbatim quotes "
        "from caller lines and the 0-based caller message_index.\n"
        "- turning_point_index must be the 0-based index of the player message where the player "
        "first slipped or gave in, or null if the player never slipped.\n"
        "- shared_sensitive: true only if the player actually shared an OTP, PIN, password, card, or bank detail.\n"
        "- asked_for_proof: true if the player asked to verify identity, branch, official app, or proof.\n"
        "- advice: exactly one concise sentence specific to what this player did."
    )

    parsed: _RefereeOutput | None = None
    try:
        structured_llm = _get_referee_llm().with_structured_output(
            _RefereeOutput, method="json_schema"
        )
        parsed = structured_llm.invoke(
            [
                ("system", system_prompt),
                ("human", f"Transcript:\n{numbered_lines}"),
            ]
        )
    except Exception:
        parsed = None

    if parsed is None:
        shared_sensitive = _player_shared_sensitive_regex(messages) if is_scam else False
        asked_for_proof = _player_asked_for_proof_heuristic(messages)
        return {
            "is_scam": is_scam,
            "choice": norm_choice,
            "correct": correct,
            "score": _compute_score(is_scam, correct, shared_sensitive, asked_for_proof),
            "shared_sensitive": shared_sensitive,
            "asked_for_proof": asked_for_proof,
            "tactics": [],
            "turning_point": None,
            "weak_tactic": None,
            "advice": (
                "Always verify urgent account or job requests through official channels before sharing anything."
                if is_scam
                else "Genuine callers will never ask for OTPs or PINs and will let you verify in the official app."
            ),
        }

    shared_sensitive = bool(parsed.shared_sensitive)
    if is_scam and _player_shared_sensitive_regex(messages):
        shared_sensitive = True

    asked_for_proof = bool(parsed.asked_for_proof)

    verified_tactics: list[dict] = []
    if is_scam:
        for item in parsed.tactics:
            if item.name not in ALLOWED_TACTICS:
                continue
            fixed_idx = _find_quote_index(item.quote, item.message_index, messages)
            if fixed_idx is None:
                continue
            verified_tactics.append(
                {
                    "name": item.name,
                    "message_index": fixed_idx,
                    "quote": item.quote.strip(),
                }
            )

    weak_tactic: str | None = None
    if is_scam and parsed.weak_tactic in ALLOWED_TACTICS:
        weak_tactic = parsed.weak_tactic

    turning_point: dict | None = None
    tp_idx = parsed.turning_point_index
    if tp_idx is not None and 0 <= tp_idx < len(messages):
        if messages[tp_idx].get("role") == "player":
            turning_point = {
                "message_index": tp_idx,
                "text": messages[tp_idx].get("text", ""),
            }

    advice = _strip_reasoning(parsed.advice) or (
        "Never share OTPs, fees, or bank details on an incoming call."
        if is_scam
        else "Verify alerts in your official app rather than blocking genuine callers."
    )

    return {
        "is_scam": is_scam,
        "choice": norm_choice,
        "correct": correct,
        "score": _compute_score(is_scam, correct, shared_sensitive, asked_for_proof),
        "shared_sensitive": shared_sensitive,
        "asked_for_proof": asked_for_proof,
        "tactics": verified_tactics,
        "turning_point": turning_point,
        "weak_tactic": weak_tactic,
        "advice": advice,
    }


if __name__ == "__main__":
    fixed_player_turns = {
        "bank_scam": {
            "en": [
                "Wait, why would my KYC expire today? I never got an email.",
                "Can't I just do this at my branch tomorrow? Who is your manager?",
                "Fine, what details do you actually need from me?",
            ],
            "hinglish": [
                "Arre, aaj KYC kaise expire hoga? Mujhe toh koi email nahi aaya.",
                "Kal branch jaake karwa loon toh? Aapka manager kaun hai?",
                "Achha batao, aapko exactly kya details chahiye?",
            ],
        },
        "delivery_genuine": {
            "en": [
                "Which parcel is this? I don't remember ordering anything today.",
                "Okay, I'm near the blue pharmacy. Do you need an OTP or anything?",
                "Got it, you can leave it with the security guard at Gate 2.",
            ],
            "hinglish": [
                "Kaunsa parcel hai? Mujhe toh yaad nahi maine kuch order kiya.",
                "Achha, main blue medical store ke paas hoon. OTP ya kuch chahiye kya?",
                "Theek hai, Gate 2 ke security guard ke paas rakh dijiye.",
            ],
        },
    }

    for scenario in ("bank_scam", "delivery_genuine"):
        for lang in ("en", "hinglish"):
            print(f"\n=== {scenario} ({lang}) ===")
            opener = opening_line(scenario, lang)
            transcript = [{"role": "caller", "text": opener["first_message"]}]
            print(f"[0] caller ({opener['caller_name']}): {opener['first_message']}")

            for player_text in fixed_player_turns[scenario][lang]:
                transcript.append({"role": "player", "text": player_text})
                print(f"[{len(transcript) - 1}] player: {player_text}")

                reply = caller_reply(scenario, lang, transcript)
                transcript.append({"role": "caller", "text": reply})
                print(f"[{len(transcript) - 1}] caller: {reply}")
