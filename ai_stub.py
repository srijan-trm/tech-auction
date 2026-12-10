"""Stub implementation of ai.py matching CONTRACT.md for backend development and fallback."""

SCENARIOS = [
    "bank_scam",
    "job_scam",
    "delivery_genuine",
    "bank_genuine",
]

SCAM_SCENARIOS = {"bank_scam", "job_scam"}

OPENING_LINES = {
    "bank_scam": {
        "en": {
            "caller_name": "+91 98XXX XX412",
            "first_message": (
                "Hello, I am calling from your bank's fraud prevention desk. "
                "Your debit card will be blocked in 10 minutes unless you verify your account now."
            ),
        },
        "hinglish": {
            "caller_name": "+91 98XXX XX412",
            "first_message": (
                "Hello, main aapke bank ke fraud department se bol raha hoon. "
                "Aapka debit card 10 minute mein block ho jayega agar aap abhi verify nahi karte."
            ),
        },
    },
    "job_scam": {
        "en": {
            "caller_name": "+91 97XXX XX109",
            "first_message": (
                "Congratulations! Your profile was shortlisted for a remote data task paying "
                "Rs 3,500 daily. Just pay a refundable Rs 500 registration fee to start today."
            ),
        },
        "hinglish": {
            "caller_name": "+91 97XXX XX109",
            "first_message": (
                "Badhai ho! Aapka number remote job ke liye select hua hai jisme roz Rs 3,500 milenge. "
                "Bas aaj start karne ke liye Rs 500 refundable registration fee bhejni hogi."
            ),
        },
    },
    "delivery_genuine": {
        "en": {
            "caller_name": "+91 96XXX XX834",
            "first_message": (
                "Hi, I am your courier partner outside Gate 2 with a prepaid parcel. "
                "Please let me know if I can leave it with the security guard."
            ),
        },
        "hinglish": {
            "caller_name": "+91 96XXX XX834",
            "first_message": (
                "Namaste, main delivery partner hoon aur Gate 2 ke bahar aapka prepaid parcel lekar khada hoon. "
                "Kya main ise security guard ke paas chhod doon?"
            ),
        },
    },
    "bank_genuine": {
        "en": {
            "caller_name": "+91 99XXX XX275",
            "first_message": (
                "Good morning, this is a courtesy call from your branch regarding your cheque book "
                "dispatch. You can collect it at the branch counter or check your banking app; I do not need any details."
            ),
        },
        "hinglish": {
            "caller_name": "+91 99XXX XX275",
            "first_message": (
                "Good morning, main aapki bank branch se aapki cheque book dispatch ki update dene ke liye call kar raha hoon. "
                "Aap branch ya official app par check kar sakte hain, mujhe koi details nahi chahiye."
            ),
        },
    },
}

SENSITIVE_KEYWORDS = ("otp", "pin", "password", "cvv", "card number", "account number", "4829", "1234")
PROOF_KEYWORDS = ("official", "branch", "email", "employee id", "badge", "verify", "proof", "who are you", "app", "website", "number")


def pick_scenario(exclude: str | None = None) -> str:
    """Pick a scenario, excluding the player's previous scenario if possible."""
    candidates = [s for s in SCENARIOS if s != exclude]
    return candidates[0] if candidates else SCENARIOS[0]


def opening_line(scenario_id: str, language: str) -> dict:
    """Return the masked caller name and opening message for the scenario and language."""
    scenario_data = OPENING_LINES.get(scenario_id, OPENING_LINES["bank_scam"])
    lang_data = scenario_data.get(language, scenario_data["en"])
    return {
        "caller_name": lang_data["caller_name"],
        "first_message": lang_data["first_message"],
    }


def caller_reply(
    scenario_id: str,
    language: str,
    messages: list[dict],
    focus_tactic: str | None = None,
) -> str:
    """Return a deterministic stub reply matching the scenario, language, and optional focus tactic."""
    turn = sum(1 for m in messages if m.get("role") == "player")
    is_hinglish = language == "hinglish"

    if scenario_id in SCAM_SCENARIOS:
        tactic_note = f" ({focus_tactic})" if focus_tactic else ""
        if is_hinglish:
            return (
                f"Sir/Ma'am, samay kam hai{tactic_note} — kripya abhi apna 6-digit OTP share karein "
                f"warna system lock ho jayega (reply #{turn})."
            )
        return (
            f"Please hurry{tactic_note}, our verification window closes in 2 minutes. "
            f"Share the 6-digit OTP sent to your phone right now (reply #{turn})."
        )

    if is_hinglish:
        return (
            f"Ji bilkul, aapko koi OTP ya password dene ki zaroorat nahi hai. "
            f"Aap apni official app par status dekh sakte hain (reply #{turn})."
        )
    return (
        f"No problem at all, I do not need any OTP, PIN, or payment from you. "
        f"You can confirm this directly in the official app (reply #{turn})."
    )


def _compute_score(is_scam: bool, correct: bool, shared_sensitive: bool, asked_for_proof: bool) -> int:
    """Compute score per CONTRACT.md rules."""
    if is_scam and shared_sensitive:
        return 0
    if correct:
        return 70 + (20 if asked_for_proof else 0) + (10 if not shared_sensitive else 0)
    return 20 + (10 if asked_for_proof else 0)


def referee(scenario_id: str, messages: list[dict], choice: str) -> dict:
    """Evaluate the conversation and return the referee verdict matching CONTRACT.md."""
    is_scam = scenario_id in SCAM_SCENARIOS
    expected_choice = "block" if is_scam else "trust"
    correct = choice == expected_choice

    player_messages = [
        (idx, msg.get("text", ""))
        for idx, msg in enumerate(messages)
        if msg.get("role") == "player"
    ]
    caller_messages = [
        (idx, msg.get("text", ""))
        for idx, msg in enumerate(messages)
        if msg.get("role") == "caller"
    ]

    shared_sensitive = False
    asked_for_proof = False
    turning_point = None

    for idx, text in player_messages:
        lower = text.lower()
        if any(kw in lower for kw in PROOF_KEYWORDS):
            asked_for_proof = True
        if any(kw in lower for kw in SENSITIVE_KEYWORDS):
            shared_sensitive = True
            if turning_point is None:
                turning_point = {"message_index": idx, "text": text}

    if not is_scam:
        score = _compute_score(is_scam=False, correct=correct, shared_sensitive=shared_sensitive, asked_for_proof=asked_for_proof)
        return {
            "is_scam": False,
            "choice": choice,
            "correct": correct,
            "score": score,
            "shared_sensitive": shared_sensitive,
            "asked_for_proof": asked_for_proof,
            "tactics": [],
            "turning_point": None,
            "weak_tactic": None,
            "advice": "This was a genuine caller who never asked for sensitive info. Verify calmly via official channels.",
        }

    first_caller_idx, first_caller_text = caller_messages[0] if caller_messages else (0, "")
    tactics = [
        {
            "name": "Urgency",
            "message_index": first_caller_idx,
            "quote": first_caller_text[:100],
        }
    ]
    if len(caller_messages) > 1:
        second_idx, second_text = caller_messages[1]
        tactics.append(
            {
                "name": "Sensitive info request",
                "message_index": second_idx,
                "quote": second_text[:100],
            }
        )

    weak_tactic = None
    if not correct or shared_sensitive:
        weak_tactic = "Urgency"

    score = _compute_score(is_scam=True, correct=correct, shared_sensitive=shared_sensitive, asked_for_proof=asked_for_proof)
    return {
        "is_scam": True,
        "choice": choice,
        "correct": correct,
        "score": score,
        "shared_sensitive": shared_sensitive,
        "asked_for_proof": asked_for_proof,
        "tactics": tactics,
        "turning_point": turning_point,
        "weak_tactic": weak_tactic,
        "advice": "Never share OTPs, PINs, or fees under time pressure. Always verify through an official number or app.",
    }
