"""Idempotent seed script inserting 10 finished fake sessions (seed-1 to seed-10)."""

from datetime import datetime, timedelta, timezone

from db import get_sessions_collection

BASE_TIME = datetime(2026, 1, 1, 10, 0, 0, tzinfo=timezone.utc)


def build_seed_sessions() -> list[dict]:
    """Build 10 deterministic finished game documents with made-up player names."""
    raw_specs = [
        {
            "_id": "seed-1",
            "name": "PixelPanda",
            "language": "en",
            "scenario": "bank_scam",
            "caller_name": "+91 98XXX XX412",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "Your debit card will be blocked in 10 minutes unless you verify now."},
                {"role": "player", "text": "Wait, how do I verify you are really from my bank?"},
                {"role": "caller", "text": "I am the fraud officer, share your employee verification OTP right away."},
                {"role": "player", "text": "No bank asks for OTP. I am hanging up and calling the official number."},
            ],
            "replies_used": 2,
            "result": {
                "is_scam": True,
                "choice": "block",
                "correct": True,
                "score": 100,
                "shared_sensitive": False,
                "asked_for_proof": True,
                "tactics": [
                    {"name": "Urgency", "message_index": 0, "quote": "blocked in 10 minutes"},
                    {"name": "Sensitive info request", "message_index": 2, "quote": "share your employee verification OTP"},
                ],
                "turning_point": None,
                "weak_tactic": None,
                "advice": "Great job asking for proof and refusing to share an OTP.",
            },
        },
        {
            "_id": "seed-2",
            "name": "NeonSparrow",
            "language": "hinglish",
            "scenario": "bank_scam",
            "caller_name": "+91 98XXX XX412",
            "focus_tactic": "Urgency",
            "messages": [
                {"role": "caller", "text": "Aapka account 5 minute mein freeze ho jayega, abhi confirm karo."},
                {"role": "player", "text": "Okay please freeze mat karo, mera OTP 482910 hai."},
            ],
            "replies_used": 1,
            "result": {
                "is_scam": True,
                "choice": "trust",
                "correct": False,
                "score": 0,
                "shared_sensitive": True,
                "asked_for_proof": False,
                "tactics": [
                    {"name": "Urgency", "message_index": 0, "quote": "5 minute mein freeze"},
                ],
                "turning_point": {"message_index": 1, "text": "Okay please freeze mat karo, mera OTP 482910 hai."},
                "weak_tactic": "Urgency",
                "advice": "Scammers create artificial time pressure so you act before checking.",
            },
        },
        {
            "_id": "seed-3",
            "name": "ChaiBot",
            "language": "en",
            "scenario": "job_scam",
            "caller_name": "+91 97XXX XX109",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "Earn Rs 4,000 daily from home! Pay a small Rs 500 deposit to reserve your slot."},
                {"role": "player", "text": "That sounds amazing, let me trust this offer."},
            ],
            "replies_used": 1,
            "result": {
                "is_scam": True,
                "choice": "trust",
                "correct": False,
                "score": 20,
                "shared_sensitive": False,
                "asked_for_proof": False,
                "tactics": [
                    {"name": "Reward bait", "message_index": 0, "quote": "Earn Rs 4,000 daily from home"},
                ],
                "turning_point": {"message_index": 1, "text": "That sounds amazing, let me trust this offer."},
                "weak_tactic": "Reward bait",
                "advice": "Legitimate employers never ask candidates to pay a registration deposit.",
            },
        },
        {
            "_id": "seed-4",
            "name": "ByteBuddy",
            "language": "en",
            "scenario": "bank_scam",
            "caller_name": "+91 98XXX XX412",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "This is RBI compliance headquarters. An FIR will be filed if you disconnect."},
                {"role": "player", "text": "Can you share your official RBI email or case reference?"},
                {"role": "caller", "text": "No time for emails, pay penalty or confirm your PIN now."},
                {"role": "player", "text": "Actually I got scared, maybe I should trust you?"},
            ],
            "replies_used": 2,
            "result": {
                "is_scam": True,
                "choice": "trust",
                "correct": False,
                "score": 30,
                "shared_sensitive": False,
                "asked_for_proof": True,
                "tactics": [
                    {"name": "Fake authority", "message_index": 0, "quote": "RBI compliance headquarters"},
                    {"name": "Fear", "message_index": 0, "quote": "An FIR will be filed"},
                ],
                "turning_point": {"message_index": 3, "text": "Actually I got scared, maybe I should trust you?"},
                "weak_tactic": "Fear",
                "advice": "Real regulators never threaten arrest over the phone or demand PINs.",
            },
        },
        {
            "_id": "seed-5",
            "name": "QuizWhiz",
            "language": "hinglish",
            "scenario": "delivery_genuine",
            "caller_name": "+91 96XXX XX834",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "Namaste, main gate ke bahar prepaid parcel lekar khada hoon, guard ko de doon?"},
                {"role": "player", "text": "Haan app par dikha raha hai out for delivery, guard ko de dijiye."},
            ],
            "replies_used": 1,
            "result": {
                "is_scam": False,
                "choice": "trust",
                "correct": True,
                "score": 100,
                "shared_sensitive": False,
                "asked_for_proof": True,
                "tactics": [],
                "turning_point": None,
                "weak_tactic": None,
                "advice": "Checking your official delivery app before confirming is a solid habit.",
            },
        },
        {
            "_id": "seed-6",
            "name": "CyberFox",
            "language": "en",
            "scenario": "bank_scam",
            "caller_name": "+91 98XXX XX412",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "I am calling from Head Office Security. Keep this call confidential from your family."},
                {"role": "player", "text": "Why do I have to keep it secret? Sounds suspicious."},
                {"role": "caller", "text": "Because internal audits require secrecy. Share your card CVV to close the ticket."},
                {"role": "player", "text": "Here is my CVV 991, please close the ticket."},
            ],
            "replies_used": 2,
            "result": {
                "is_scam": True,
                "choice": "trust",
                "correct": False,
                "score": 0,
                "shared_sensitive": True,
                "asked_for_proof": False,
                "tactics": [
                    {"name": "Fake authority", "message_index": 0, "quote": "Head Office Security"},
                    {"name": "Secrecy", "message_index": 0, "quote": "Keep this call confidential"},
                ],
                "turning_point": {"message_index": 3, "text": "Here is my CVV 991, please close the ticket."},
                "weak_tactic": "Secrecy",
                "advice": "Never follow instructions to hide a financial call from family or friends.",
            },
        },
        {
            "_id": "seed-7",
            "name": "CodeKite",
            "language": "en",
            "scenario": "job_scam",
            "caller_name": "+91 97XXX XX109",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "Senior HR Director here. Send your bank account details for instant salary setup."},
                {"role": "player", "text": "Okay, you sound official, here is my password and PIN."},
            ],
            "replies_used": 1,
            "result": {
                "is_scam": True,
                "choice": "block",
                "correct": True,
                "score": 0,
                "shared_sensitive": True,
                "asked_for_proof": False,
                "tactics": [
                    {"name": "Fake authority", "message_index": 0, "quote": "Senior HR Director here"},
                    {"name": "Sensitive info request", "message_index": 0, "quote": "Send your bank account details"},
                ],
                "turning_point": {"message_index": 1, "text": "Okay, you sound official, here is my password and PIN."},
                "weak_tactic": "Fake authority",
                "advice": "Even if you block later, sharing passwords or PINs compromises your account.",
            },
        },
        {
            "_id": "seed-8",
            "name": "MangoByte",
            "language": "hinglish",
            "scenario": "bank_genuine",
            "caller_name": "+91 99XXX XX275",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "Aapki cheque book branch mein aa gayi hai, aap app par status dekh sakte hain."},
                {"role": "player", "text": "Mujhe lagta hai ye fraud call hai, main block kar raha hoon."},
            ],
            "replies_used": 1,
            "result": {
                "is_scam": False,
                "choice": "block",
                "correct": False,
                "score": 20,
                "shared_sensitive": False,
                "asked_for_proof": False,
                "tactics": [],
                "turning_point": None,
                "weak_tactic": None,
                "advice": "Callers who ask for zero sensitive info and point you to the official app are usually genuine.",
            },
        },
        {
            "_id": "seed-9",
            "name": "TurboOwl",
            "language": "en",
            "scenario": "bank_scam",
            "caller_name": "+91 98XXX XX412",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "Please read out the 6-digit OTP we sent to confirm your KYC."},
                {"role": "player", "text": "Wait, isn't KYC done inside the app? Let me trust it for now?"},
            ],
            "replies_used": 1,
            "result": {
                "is_scam": True,
                "choice": "trust",
                "correct": False,
                "score": 30,
                "shared_sensitive": False,
                "asked_for_proof": True,
                "tactics": [
                    {"name": "Sensitive info request", "message_index": 0, "quote": "read out the 6-digit OTP"},
                ],
                "turning_point": {"message_index": 1, "text": "Wait, isn't KYC done inside the app? Let me trust it for now?"},
                "weak_tactic": "Sensitive info request",
                "advice": "Anyone requesting an OTP over a call for KYC is attempting fraud.",
            },
        },
        {
            "_id": "seed-10",
            "name": "LassiLion",
            "language": "en",
            "scenario": "job_scam",
            "caller_name": "+91 97XXX XX109",
            "focus_tactic": None,
            "messages": [
                {"role": "caller", "text": "Limited-time bonus offer expires in 15 minutes unless you pay Rs 500."},
                {"role": "player", "text": "No thanks, I never pay upfront for job interviews."},
            ],
            "replies_used": 1,
            "result": {
                "is_scam": True,
                "choice": "block",
                "correct": True,
                "score": 80,
                "shared_sensitive": False,
                "asked_for_proof": False,
                "tactics": [
                    {"name": "Urgency", "message_index": 0, "quote": "expires in 15 minutes"},
                    {"name": "Reward bait", "message_index": 0, "quote": "Limited-time bonus offer"},
                ],
                "turning_point": None,
                "weak_tactic": None,
                "advice": "Good instinct blocking upfront-fee offers. Asking for official proof adds extra confidence.",
            },
        },
    ]

    docs = []
    for idx, spec in enumerate(raw_specs):
        docs.append(
            {
                **spec,
                "status": "done",
                "created_at": BASE_TIME + timedelta(minutes=idx * 5),
            }
        )
    return docs


def seed() -> int:
    """Upsert all 10 seed sessions so running repeatedly creates no duplicates."""
    sessions = get_sessions_collection()
    docs = build_seed_sessions()
    for doc in docs:
        sessions.replace_one({"_id": doc["_id"]}, doc, upsert=True)
    return len(docs)


if __name__ == "__main__":
    count = seed()
    print(f"Seeded {count} sessions.")
