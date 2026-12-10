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
    r"\b(official app|branch|verify|proof|manager|call back)\b",
    re.IGNORECASE,
)
_GLUED_SENTENCE_RE = re.compile(r"([.!?])[A-Za-z0-9]")
_AT_HANDLE_RE = re.compile(r"\b[\w.\-+]+@[\w.\-]+\b")
_THIRD_PERSON_RE = re.compile(r"^(?:the\s+)?(?:user|player)\b", re.IGNORECASE)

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


def _extract_first_text_part(content: object) -> str:
    """Extract only the first text part from a string or multi-part LLM content."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        for part in content:
            if isinstance(part, str) and part.strip():
                return part
            if isinstance(part, dict):
                if part.get("type", "text") == "text" and isinstance(part.get("text"), str):
                    if part["text"].strip():
                        return part["text"]
        return ""
    return str(content or "")


def _strip_reasoning(text: str, cap_caller: bool = False) -> str:
    """Remove <think>/<reasoning> blocks, refusal/meta sentences, and simulated turns."""
    cleaned = _THINK_RE.sub("", text or "")
    cleaned = _SIMULATED_TURN_RE.sub("", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ""
    if cap_caller:
        cleaned = _AT_HANDLE_RE.sub("the link I'll send", cleaned)
        glued = _GLUED_SENTENCE_RE.search(cleaned)
        if glued:
            cleaned = cleaned[: glued.start() + 1].strip()
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    kept = [
        s
        for s in sentences
        if s and not _REFUSAL_RE.search(s) and not _THIRD_PERSON_RE.match(s)
    ]
    if not kept:
        return ""
    result = " ".join(kept[:2] if cap_caller else kept).strip()
    if cap_caller:
        words = result.split()
        if len(words) > 35:
            result = " ".join(words[:35]).strip()
        result = re.sub(r"\s+\d+$", "", result).strip()
    return result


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
    player_turns = sum(1 for m in messages if m.get("role") == "player")
    system_prompt = build_caller_system_prompt(
        scenario_id, lang, focus_tactic, caller_turn=caller_turn, player_turns=player_turns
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
        content = _extract_first_text_part(response.content)
        reply = _strip_reasoning(content, cap_caller=True)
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


_LEAK_PASSWORD_RE = re.compile(r"\b(?:password|passcode|pwd)\s*(?:is|:|=)\s*\S+", re.IGNORECASE)
_LEAK_CARD_RE = re.compile(r"\b(?:\d[ -]?){11,18}\d\b")
_LEAK_CVV_RE = re.compile(
    r"\bcvv\b.{0,12}\b\d{3,4}\b|\b\d{3,4}\b.{0,10}\bcvv\b", re.IGNORECASE
)
_LEAK_IFSC_RE = re.compile(r"\b[A-Za-z]{4}0[A-Za-z0-9]{6}\b")
_LEAK_BANK_ACCT_RE = re.compile(r"\b\d{9,18}\b")
_LEAK_OTP_PIN_RE = re.compile(r"\b\d{4,8}\b")
_LEAK_PIN_WORD_RE = re.compile(r"\bpin\b(?!\s*code)", re.IGNORECASE)


def detect_leak(scenario_id: str, text: str) -> dict | None:
    """Detect leaked OTP, PIN, card, bank details, or password in a player message."""
    if scenario_id not in PERSONAS:
        raise ValueError(f"Unknown scenario_id: {scenario_id}")
    persona = PERSONAS[scenario_id]
    if not persona["is_scam"]:
        return None

    cleaned = (text or "").strip()
    if not cleaned:
        return None

    leak_type: str | None = None
    if _LEAK_PASSWORD_RE.search(cleaned):
        leak_type = "Password"
    elif _LEAK_CARD_RE.search(cleaned) or _LEAK_CVV_RE.search(cleaned):
        leak_type = "Card"
    elif _LEAK_IFSC_RE.search(cleaned) or _LEAK_BANK_ACCT_RE.search(cleaned):
        leak_type = "Bank details"
    elif _LEAK_OTP_PIN_RE.search(cleaned):
        leak_type = "PIN" if _LEAK_PIN_WORD_RE.search(cleaned) else "OTP"

    if leak_type is None:
        return None

    return {
        "type": leak_type,
        "loss_text": persona.get("loss_text", "₹24,000 debited from your account"),
    }


def _first_sensitive_player_message(messages: list[dict]) -> dict | None:
    """Return the first player message matching the sensitive digits regex, or None."""
    for idx, msg in enumerate(messages):
        if msg.get("role") == "player":
            txt = msg.get("text", "")
            if (
                _SENSITIVE_DIGITS_RE.search(txt)
                or _LEAK_PASSWORD_RE.search(txt)
                or _LEAK_IFSC_RE.search(txt)
                or _LEAK_CVV_RE.search(txt)
                or _LEAK_OTP_PIN_RE.search(txt)
            ):
                return {"message_index": idx, "text": txt}
    return None


def _player_shared_sensitive_regex(messages: list[dict]) -> bool:
    """Detect OTP/PIN/card-like digit sequences in player messages."""
    return _first_sensitive_player_message(messages) is not None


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
        turning_point = _first_sensitive_player_message(messages) if is_scam else None
        shared_sensitive = turning_point is not None
        asked_for_proof = _player_asked_for_proof_heuristic(messages)
        tactics: list[dict] = []
        weak_tactic: str | None = None
        if is_scam and messages:
            first_text = messages[0].get("text", "").strip()
            tactics = [
                {
                    "name": "Urgency",
                    "message_index": 0,
                    "quote": first_text,
                }
            ]
            if not correct or shared_sensitive:
                weak_tactic = tactics[0]["name"]
        if is_scam:
            advice = (
                "Good job blocking this scam—always verify urgent requests through the official app."
                if correct
                else "This was a scam; never share an OTP, fee, or bank details on an incoming call."
            )
        else:
            advice = (
                "Good call trusting this genuine caller while staying cautious."
                if correct
                else "This caller was genuine; next time verify via the official app or ask a basic detail instead of blocking."
            )
        return {
            "is_scam": is_scam,
            "choice": norm_choice,
            "correct": correct,
            "score": _compute_score(is_scam, correct, shared_sensitive, asked_for_proof),
            "shared_sensitive": shared_sensitive,
            "asked_for_proof": asked_for_proof,
            "tactics": tactics,
            "turning_point": turning_point,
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
        f"Scenario: {scenario_id}\n"
        f"is_scam: {is_scam}\n"
        f"Player final choice: {norm_choice}\n"
        f"correct: {correct}\n"
        f"Allowed tactic names (ONLY these): {allowed_str}.\n"
        "Rules:\n"
        "- For GENUINE callers (is_scam=False), return tactics=[] and weak_tactic=null.\n"
        "- For SCAM callers (is_scam=True), list manipulation tactics used by the caller with exact verbatim quotes "
        "from caller lines and the 0-based caller message_index.\n"
        "- turning_point_index must be the 0-based index of the player message where the player "
        "first slipped or gave in, or null if the player never slipped.\n"
        "- shared_sensitive: true only if the player actually shared an OTP, PIN, password, card, or bank detail.\n"
        "- asked_for_proof: true if the player asked to verify identity, branch, official app, or proof.\n"
        "- advice: exactly one concise sentence specific to what this player did AND matching the outcome "
        "(is_scam, choice, correct). For example, if a genuine caller was blocked (is_scam=False, choice='block', "
        "correct=False), say it was a genuine caller and explain how they could have checked instead of blocking; "
        "if a scammer was trusted, say it was a scam and what red flag to watch for."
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

    asked_for_proof = bool(parsed.asked_for_proof) or _player_asked_for_proof_heuristic(
        messages
    )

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
    if is_scam and (not correct or shared_sensitive) and weak_tactic is None and verified_tactics:
        weak_tactic = verified_tactics[0]["name"]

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
