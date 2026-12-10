"""MongoDB persistence and aggregation helpers for ScamGym."""

from datetime import datetime, timezone
import os
import uuid

from dotenv import load_dotenv
from pymongo import MongoClient, ReturnDocument

load_dotenv()

DEFAULT_MONGO_URI = "mongodb://localhost:27017/scamgym"

_client: MongoClient | None = None


def get_client() -> MongoClient:
    """Return a cached MongoClient configured with a 2s server selection timeout."""
    global _client
    if _client is None:
        mongo_uri = os.getenv("MONGO_URI") or DEFAULT_MONGO_URI
        _client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
    return _client


def get_sessions_collection():
    """Return the `sessions` collection from the configured database."""
    client = get_client()
    db = client.get_default_database(default="scamgym")
    return db["sessions"]


def get_last_player_context(name: str) -> tuple[str | None, str | None]:
    """Return (last_scenario, last_weak_tactic) for a player name."""
    sessions = get_sessions_collection()
    last_session = sessions.find_one(
        {"name": name},
        {"scenario": 1},
        sort=[("created_at", -1)],
    )
    last_scenario = last_session.get("scenario") if last_session else None

    last_finished = sessions.find_one(
        {"name": name, "status": "done", "result": {"$ne": None}},
        {"result.weak_tactic": 1},
        sort=[("created_at", -1)],
    )
    last_weak_tactic = None
    if last_finished:
        last_weak_tactic = (last_finished.get("result") or {}).get("weak_tactic")

    return last_scenario, last_weak_tactic


def create_session(
    name: str,
    language: str,
    scenario: str,
    caller_name: str,
    first_message: str,
    focus_tactic: str | None = None,
) -> dict:
    """Insert and return a new active session document."""
    doc = {
        "_id": str(uuid.uuid4()),
        "name": name,
        "language": language,
        "scenario": scenario,
        "caller_name": caller_name,
        "focus_tactic": focus_tactic,
        "messages": [{"role": "caller", "text": first_message}],
        "replies_used": 0,
        "status": "active",
        "result": None,
        "created_at": datetime.now(timezone.utc),
    }
    get_sessions_collection().insert_one(doc)
    return doc


def get_session(session_id: str) -> dict | None:
    """Fetch a session document by its _id."""
    return get_sessions_collection().find_one({"_id": session_id})


def reserve_reply_slot(session_id: str, player_message: str) -> dict | None:
    """Atomically increment replies_used (< 6) and append the player message."""
    return get_sessions_collection().find_one_and_update(
        {"_id": session_id, "status": "active", "replies_used": {"$lt": 6}},
        {
            "$inc": {"replies_used": 1},
            "$push": {"messages": {"role": "player", "text": player_message}},
        },
        return_document=ReturnDocument.AFTER,
    )


def rollback_reply_slot(session_id: str) -> dict | None:
    """Undo a reserved reply slot by decrementing replies_used and popping the last message."""
    return get_sessions_collection().find_one_and_update(
        {"_id": session_id, "status": "active", "replies_used": {"$gt": 0}},
        {
            "$inc": {"replies_used": -1},
            "$pop": {"messages": 1},
        },
        return_document=ReturnDocument.AFTER,
    )


def append_caller_reply(session_id: str, reply_text: str) -> dict | None:
    """Append the caller's reply to the session message history."""
    return get_sessions_collection().find_one_and_update(
        {"_id": session_id},
        {"$push": {"messages": {"role": "caller", "text": reply_text}}},
        return_document=ReturnDocument.AFTER,
    )


def save_result_if_unset(session_id: str, result_data: dict) -> dict | None:
    """Atomically save result and mark session done only if result is currently null."""
    return get_sessions_collection().find_one_and_update(
        {"_id": session_id, "result": None},
        {"$set": {"result": result_data, "status": "done"}},
        return_document=ReturnDocument.AFTER,
    )


def compute_rank(score: int | float) -> int:
    """Return 1 + number of distinct player names whose best score exceeds `score`."""
    pipeline = [
        {"$match": {"status": "done", "result.score": {"$ne": None}}},
        {"$group": {"_id": "$name", "best_score": {"$max": "$result.score"}}},
        {"$match": {"best_score": {"$gt": score}}},
        {"$count": "higher_count"},
    ]
    rows = list(get_sessions_collection().aggregate(pipeline))
    higher = rows[0]["higher_count"] if rows else 0
    return 1 + higher


def get_leaderboard() -> list[dict]:
    """Return top 10 players ordered by their best score descending."""
    pipeline = [
        {"$match": {"status": "done", "result.score": {"$ne": None}}},
        {"$group": {"_id": "$name", "score": {"$max": "$result.score"}}},
        {"$sort": {"score": -1, "_id": 1}},
        {"$limit": 10},
        {"$project": {"_id": 0, "name": "$_id", "score": 1}},
    ]
    return list(get_sessions_collection().aggregate(pipeline))


def get_stats() -> list[dict]:
    """Return counts of weak_tactic across finished games."""
    pipeline = [
        {"$match": {"status": "done", "result.weak_tactic": {"$type": "string", "$ne": ""}}},
        {"$group": {"_id": "$result.weak_tactic", "count": {"$sum": 1}}},
        {"$sort": {"count": -1, "_id": 1}},
        {"$project": {"_id": 0, "tactic": "$_id", "count": 1}},
    ]
    return list(get_sessions_collection().aggregate(pipeline))
