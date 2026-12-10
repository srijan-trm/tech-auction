You are building the BACKEND of ScamGym, a 3-person, 3-hour project.
First read CONTRACT.md and follow it exactly. Show me a short plan, then build.

You may create or edit ONLY: app.py, db.py, ai_stub.py, seed.py, requirements.txt, .gitignore, .env.example.
Never create or edit ai.py, prompts.py, templates/ or static/.

Step 1 (first 20 minutes, then commit so Vinod can use it)
- Flask app serving templates/index.html at / and every route in the contract, returning realistic fake data.
- ai_stub.py with the same four functions as the contract, returning fixed data.
- app.py does: try `import ai`, except ImportError use ai_stub. Print which one loaded.

Step 2
- db.py with pymongo, one collection `sessions`: _id (uuid4 string), name, language, scenario, caller_name,
  focus_tactic, messages, replies_used, status ("active" or "done"), result, created_at.  
- /start: pick the scenario with pick_scenario, excluding this name's last one. If the name's last result has
  a weak_tactic, pass it as focus_tactic to caller_reply for this session.
- /reply: append the player message, call caller_reply with the full history, append the reply.
- /result: call referee once, save it, return it with rank and messages. A repeat call returns the saved result.
- /leaderboard and /stats with MongoDB aggregation pipelines. /stats counts weak_tactic.

Rules
- Never send scenario id or is_scam to the browser before /result.
- Validate input: name 1-20 chars, message 1-300 chars, choice trust|block, language en|hinglish.
  Reject /reply after 6 replies or after the result. Make the 6-reply limit safe against double clicks.
- Never crash on an AI or database error; return {"error": ...}.
- seed.py inserts 10 finished fake games with clearly made-up names; running it twice must not duplicate them.
- requirements.txt: flask, pymongo, python-dotenv, langchain-core, langchain-groq, pydantic.
- /start saves first_message as the first message in messages, with role "caller".
- Store focus_tactic in the session at /start and reuse it in every /reply call to caller_reply.
- GET / returns a plain "frontend not ready" message if templates/index.html does not exist.
- MongoClient uses serverSelectionTimeoutMS=2000 so a down database fails fast.
- Reply limit: one atomic find_one_and_update that increments replies_used only where status is "active"
  and replies_used < 6. If nothing matches, return 409.
- Result: save only where result is null, using an atomic update. If the referee fails, do not mark the
  session done, so the player can retry.
- Error statuses: 400 validation, 404 unknown session, 409 wrong state, 502 AI failure, 503 database failure.
- rank = 1 + number of names whose best score is higher than this game's score.
- seed.py uses fixed _ids seed-1 to seed-10 with upserts, and varied weak_tactic values so /stats is not empty.
- .gitignore includes .env, venv/ and __pycache__/.
- /result returns 409 {"error": "Send at least one message first"} if replies_used is 0.
- /reply uses one atomic update that both increments replies_used and pushes the player message.
  If caller_reply then fails, undo both (decrement replies_used, remove that message) and return 502.
- If a /result save matches nothing because another request saved first, re-read the session and return the saved result.

Finish by running every route with Flask's test client and showing me the output. Also test: each validation
error, a 7th reply, /result with 0 replies, a double /result, a repeat /result with a different choice,
a reply after the result, and a failing caller_reply (stub raises) to confirm the count is restored.
