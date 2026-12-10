# ScamGym: shared contract
Everyone follows this exactly. Change it only if all 3 agree.

## Product
The player chats with an unknown caller who may be a scammer or genuine, then taps TRUST or BLOCK.
The app reveals the truth, a score, the manipulation tactics used and one tip.

## Stack
Flask, MongoDB (pymongo), LangChain (langchain-core + langchain-groq), plain HTML/CSS/JS.
Do NOT add: React, Next.js, Vue, Angular, Solid, Three.js, Node, Express, FastAPI, Django, Streamlit,
LangGraph (do not install the `langchain` meta-package or use agents), Pandas, NumPy, Matplotlib,
Firebase, Supabase, Redis, MySQL, PostgreSQL, or AWS/Azure/GCP hosting. The app runs on a laptop.

## Files and owners
- Srijan: app.py, db.py, ai_stub.py, seed.py, requirements.txt, .gitignore, .env.example
- Yashas: ai.py, prompts.py, test_ai.py
- Vinod: templates/index.html, static/app.js, static/style.css
Never edit another person's files.

## .env (never commit)
GROQ_API_KEY=
LLM_MODEL=openai/gpt-oss-120b
MONGO_URI=mongodb://localhost:27017/scamgym
DEMO_MODE=0
# DEMO_MODE=1 makes ai.py return canned caller replies and a canned referee result without calling Groq (Yashas implements this). Default is 0.

## Python interface (ai.py, called by app.py)
pick_scenario(exclude: str | None = None) -> str
opening_line(scenario_id: str, language: str) -> dict      # {"caller_name": str, "first_message": str}
caller_reply(scenario_id: str, language: str, messages: list[dict], focus_tactic: str | None = None) -> str
detect_leak(scenario_id: str, text: str) -> dict | None   # {"type": str, "loss_text": str} on scam leak
referee(scenario_id: str, messages: list[dict], choice: str) -> dict

messages: [{"role": "caller" | "player", "text": str}]
language: "en" | "hinglish"
choice:   "trust" | "block"
Scenarios: bank_scam, job_scam, courier_customs_scam, electricity_scam, prize_scam, delivery_genuine, bank_genuine, electricity_genuine
caller_name is a masked number such as "+91 98XXX XX412" for every scenario, so it gives nothing away.

## referee() returns
{
  "is_scam": true,
  "choice": "block",
  "correct": true,
  "score": 90,
  "shared_sensitive": false,
  "asked_for_proof": true,
  "tactics": [{"name": "Urgency", "message_index": 2, "quote": "..."}],
  "turning_point": {"message_index": 5, "text": "..."},
  "weak_tactic": null,
  "advice": "..."
}
- message_index is the 0-based position in `messages`.
- turning_point is null if the player never slipped.
- Tactic names, only these: Urgency, Fake authority, Fear, Reward bait, Secrecy, Sensitive info request
- Genuine caller: tactics is [].
- tactics[].message_index always points to a caller message. turning_point.message_index always points to a player message.
- For genuine callers: tactics is [] and weak_tactic is null.

## Score (computed in Python, not by the LLM)
- Scam and the player shared an OTP, PIN, password, card or bank detail: 0
- Correct choice: 70, plus 20 if they asked for proof, plus 10 if they shared nothing sensitive
- Wrong choice: 20, plus 10 if they asked for proof
- The score is computed inside referee() in ai.py. app.py only passes it through and never recomputes it.

## HTTP API (JSON)
POST /start      {"name": str, "language": str}
  -> {"session_id", "caller_name", "first_message", "max_replies": 6}
    first_message is stored as messages[0] with role "caller", so message_index 0 is always the caller's opening line.
POST /reply      {"session_id", "message"}
  -> {"reply", "replies_used", "must_decide", "game_over", "leak"}      # must_decide true on 6th reply; if game_over is true, also includes "result" and reply is null
POST /result     {"session_id", "choice"}
  -> everything from referee() plus {"rank", "messages"}
  rank = 1 + the number of names whose best score is higher than this game's score.
  Requires at least 1 player reply, otherwise 409 {"error": "Send at least one message first"}.
  A repeat call for a finished game returns the saved result with status 200 and ignores the new choice.
GET  /leaderboard -> [{"name", "score"}]            # best score per name, top 10
GET  /stats       -> [{"tactic", "count"}]          # tactics that fooled players
Errors: {"error": "message"} with status 400 (bad input), 404 (unknown session), 409 (wrong state: reply limit reached, reply after the result, or /result before any reply), 502 (AI failure), 503 (database failure). The UI shows a friendly message for any non-200.