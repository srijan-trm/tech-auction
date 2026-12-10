"""Flask backend for ScamGym implementing CONTRACT.md."""

import os
import uuid
from datetime import datetime, timezone

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from pymongo.errors import PyMongoError

import db

try:
    import ai

    print("Loaded AI module: ai")
except ImportError:
    import ai_stub as ai

    print("Loaded AI module: ai_stub")

load_dotenv()

app = Flask(__name__)

MAX_REPLIES = 6
VALID_LANGUAGES = {"en", "hinglish"}
VALID_CHOICES = {"trust", "block"}

_MEM_SESSIONS: dict[str, dict] = {}


def _mem_last_player_context(name: str) -> tuple[str | None, str | None]:
    matches = [s for s in _MEM_SESSIONS.values() if s["name"] == name]
    matches.sort(key=lambda s: s["created_at"], reverse=True)
    last_scenario = matches[0]["scenario"] if matches else None
    last_weak = None
    for s in matches:
        if s["status"] == "done" and s["result"] is not None:
            last_weak = s["result"].get("weak_tactic")
            break
    return last_scenario, last_weak


def _mem_compute_rank(score: int | float) -> int:
    best_by_name: dict[str, float] = {}
    for s in _MEM_SESSIONS.values():
        if s["status"] == "done" and s["result"] is not None:
            sc = s["result"].get("score")
            if sc is not None:
                n = s["name"]
                if n not in best_by_name or sc > best_by_name[n]:
                    best_by_name[n] = sc
    return 1 + sum(1 for sc in best_by_name.values() if sc > score)


def _mem_stats() -> list[dict]:
    counts: dict[str, int] = {}
    for s in _MEM_SESSIONS.values():
        if s["status"] == "done" and s["result"] is not None:
            wt = s["result"].get("weak_tactic")
            if isinstance(wt, str) and wt:
                counts[wt] = counts.get(wt, 0) + 1
    return [
        {"tactic": k, "count": v}
        for k, v in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    ]


def _mem_leaderboard() -> list[dict]:
    best_by_name: dict[str, float] = {}
    for s in _MEM_SESSIONS.values():
        if s["status"] == "done" and s["result"] is not None:
            sc = s["result"].get("score")
            if sc is not None:
                n = s["name"]
                if n not in best_by_name or sc > best_by_name[n]:
                    best_by_name[n] = sc
    return [
        {"name": k, "score": v}
        for k, v in sorted(best_by_name.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    ]


def _error(message: str, status: int):
    return jsonify({"error": message}), status


def _parse_json_body() -> dict | None:
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else None


def _validate_str(value: object, min_len: int, max_len: int) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = value.strip()
    if len(cleaned) < min_len or len(cleaned) > max_len:
        return None
    return cleaned


@app.get("/")
def index():
    """Serve frontend index.html if present, otherwise return plain readiness message."""
    index_path = os.path.join(app.root_path, "templates", "index.html")
    if os.path.exists(index_path):
        return render_template("index.html")
    return "frontend not ready", 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.post("/start")
def start():
    """Start a new caller simulation session."""
    data = _parse_json_body()
    if data is None:
        return _error("Invalid JSON body", 400)

    name = _validate_str(data.get("name"), 1, 20)
    if name is None:
        return _error("name must be 1-20 characters", 400)

    language = data.get("language")
    if language not in VALID_LANGUAGES:
        return _error("language must be 'en' or 'hinglish'", 400)

    try:
        last_scenario, focus_tactic = db.get_last_player_context(name)
    except PyMongoError:
        last_scenario, focus_tactic = _mem_last_player_context(name)

    try:
        scenario_id = ai.pick_scenario(exclude=last_scenario)
        opening = ai.opening_line(scenario_id, language)
        caller_name = opening["caller_name"]
        first_message = opening["first_message"]
        if not isinstance(caller_name, str) or not isinstance(first_message, str):
            raise ValueError("Invalid opening_line payload")
    except Exception:
        return _error("AI service failed while starting game", 502)

    try:
        session = db.create_session(
            name=name,
            language=language,
            scenario=scenario_id,
            caller_name=caller_name,
            first_message=first_message,
            focus_tactic=focus_tactic,
        )
    except PyMongoError:
        session = {
            "_id": str(uuid.uuid4()),
            "name": name,
            "language": language,
            "scenario": scenario_id,
            "caller_name": caller_name,
            "focus_tactic": focus_tactic,
            "messages": [{"role": "caller", "text": first_message}],
            "replies_used": 0,
            "status": "active",
            "result": None,
            "created_at": datetime.now(timezone.utc),
        }
        _MEM_SESSIONS[session["_id"]] = session

    return jsonify(
        {
            "session_id": session["_id"],
            "caller_name": caller_name,
            "first_message": first_message,
            "max_replies": MAX_REPLIES,
        }
    )


@app.post("/reply")
def reply():
    """Accept a player reply, get caller response, and enforce the 6-reply limit atomically."""
    data = _parse_json_body()
    if data is None:
        return _error("Invalid JSON body", 400)

    session_id = _validate_str(data.get("session_id"), 1, 100)
    if session_id is None:
        return _error("session_id is required", 400)

    message = _validate_str(data.get("message"), 1, 300)
    if message is None:
        return _error("message must be 1-300 characters", 400)

    use_mem = session_id in _MEM_SESSIONS
    if use_mem:
        existing = _MEM_SESSIONS[session_id]
        if existing["status"] != "active":
            return _error("Game has already ended", 409)
        if existing["replies_used"] >= MAX_REPLIES:
            return _error("Reply limit reached", 409)
        existing["replies_used"] += 1
        existing["messages"].append({"role": "player", "text": message})
        session = existing
    else:
        try:
            session = db.reserve_reply_slot(session_id, message)
            if session is None:
                existing = db.get_session(session_id)
                if existing is None:
                    return _error("Session not found", 404)
                if existing.get("status") != "active":
                    return _error("Game has already ended", 409)
                return _error("Reply limit reached", 409)
        except PyMongoError:
            return _error("Database unavailable", 503)

    leak = None
    if hasattr(ai, "detect_leak"):
        try:
            leak = ai.detect_leak(session["scenario"], message)
        except Exception:
            leak = None

    if leak is not None:
        try:
            verdict = ai.referee(session["scenario"], session["messages"], "trust")
            if not isinstance(verdict, dict) or "score" not in verdict:
                raise ValueError("Invalid referee payload")
        except Exception:
            if use_mem:
                _MEM_SESSIONS[session_id]["replies_used"] -= 1
                _MEM_SESSIONS[session_id]["messages"].pop()
            else:
                try:
                    db.rollback_reply_slot(session_id)
                except PyMongoError:
                    pass
            return _error("AI service failed while evaluating leak", 502)

        if use_mem:
            if session["result"] is None:
                session["result"] = verdict
                session["status"] = "done"
            final_result = session["result"]
            final_messages = session["messages"]
            rank = _mem_compute_rank(final_result["score"])
        else:
            try:
                saved_session = db.save_result_if_unset(session_id, verdict)
                if saved_session is None:
                    saved_session = db.get_session(session_id)
                    if saved_session is None:
                        return _error("Session not found", 404)
                    if saved_session.get("result") is None:
                        return _error("Could not save result", 409)
                final_result = saved_session["result"]
                final_messages = saved_session["messages"]
                rank = db.compute_rank(final_result["score"])
            except PyMongoError:
                return _error("Database unavailable", 503)

        return jsonify(
            {
                "reply": None,
                "replies_used": session["replies_used"],
                "must_decide": False,
                "game_over": True,
                "leak": leak,
                "result": {**final_result, "rank": rank, "messages": final_messages},
            }
        )

    try:
        reply_text = ai.caller_reply(
            session["scenario"],
            session["language"],
            session["messages"],
            focus_tactic=session.get("focus_tactic"),
        )
        if not isinstance(reply_text, str) or not reply_text.strip():
            raise ValueError("Invalid caller_reply output")
    except Exception:
        if use_mem:
            _MEM_SESSIONS[session_id]["replies_used"] -= 1
            _MEM_SESSIONS[session_id]["messages"].pop()
        else:
            try:
                db.rollback_reply_slot(session_id)
            except PyMongoError:
                pass
        return _error("AI service failed while generating reply", 502)

    if use_mem:
        session["messages"].append({"role": "caller", "text": reply_text})
        updated = session
    else:
        try:
            updated = db.append_caller_reply(session_id, reply_text)
        except PyMongoError:
            return _error("Database unavailable", 503)

    replies_used = (updated or session)["replies_used"]
    return jsonify(
        {
            "reply": reply_text,
            "replies_used": replies_used,
            "must_decide": replies_used >= MAX_REPLIES,
            "game_over": False,
            "leak": None,
        }
    )


@app.post("/result")
def result():
    """Evaluate the player's TRUST/BLOCK decision, persist once, and return result with rank."""
    data = _parse_json_body()
    if data is None:
        return _error("Invalid JSON body", 400)

    session_id = _validate_str(data.get("session_id"), 1, 100)
    if session_id is None:
        return _error("session_id is required", 400)

    choice = data.get("choice")
    if choice not in VALID_CHOICES:
        return _error("choice must be 'trust' or 'block'", 400)

    use_mem = session_id in _MEM_SESSIONS
    if use_mem:
        session = _MEM_SESSIONS[session_id]
    else:
        try:
            session = db.get_session(session_id)
        except PyMongoError:
            return _error("Database unavailable", 503)

    if session is None:
        return _error("Session not found", 404)

    if session.get("result") is not None:
        saved_result = session["result"]
        if use_mem:
            rank = _mem_compute_rank(saved_result["score"])
        else:
            try:
                rank = db.compute_rank(saved_result["score"])
            except PyMongoError:
                return _error("Database unavailable", 503)
        return jsonify({**saved_result, "rank": rank, "messages": session["messages"]})

    if session.get("replies_used", 0) == 0:
        return _error("Send at least one message first", 409)

    try:
        verdict = ai.referee(session["scenario"], session["messages"], choice)
        if not isinstance(verdict, dict) or "score" not in verdict:
            raise ValueError("Invalid referee payload")
    except Exception:
        return _error("AI service failed while evaluating result", 502)

    if use_mem:
        if session["result"] is None:
            session["result"] = verdict
            session["status"] = "done"
        final_result = session["result"]
        final_messages = session["messages"]
        rank = _mem_compute_rank(final_result["score"])
    else:
        try:
            saved_session = db.save_result_if_unset(session_id, verdict)
            if saved_session is None:
                saved_session = db.get_session(session_id)
                if saved_session is None:
                    return _error("Session not found", 404)
                if saved_session.get("result") is None:
                    return _error("Could not save result", 409)

            final_result = saved_session["result"]
            final_messages = saved_session["messages"]
            rank = db.compute_rank(final_result["score"])
        except PyMongoError:
            return _error("Database unavailable", 503)

    return jsonify({**final_result, "rank": rank, "messages": final_messages})


@app.get("/leaderboard")
def leaderboard():
    """Return top 10 players by best score."""
    try:
        rows = db.get_leaderboard()
    except PyMongoError:
        rows = _mem_leaderboard()
    return jsonify(rows)


@app.get("/stats")
def stats():
    """Return counts of tactics that fooled players."""
    try:
        rows = db.get_stats()
    except PyMongoError:
        rows = _mem_stats()
    return jsonify(rows)


if __name__ == "__main__":
    app.run(debug=True, port=5000)
