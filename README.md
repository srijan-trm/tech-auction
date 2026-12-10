# ScamGym

An interactive anti-scam training game where players chat with an unknown caller—who may be a scammer or a genuine caller—and decide whether to **TRUST** or **BLOCK** them. Afterward, a referee evaluates the transcript, computes a score, highlights manipulation tactics and any turning point, and gives tailored advice.

---

## Project Structure

```text
.
├── CONTRACT.md               # Shared product, schema, scoring, and HTTP/Python API contract
├── app.py                    # Flask backend & HTTP API (loads ai, falls back to ai_stub)
├── db.py                     # MongoDB persistence, atomic slot/result updates, aggregations
├── seed.py                   # Idempotent seed script inserting 10 finished games (seed-1..seed-10)
├── ai.py                     # LangChain + ChatGroq caller & structured-output referee chains
├── prompts.py                # Caller personas (en/hinglish) and prompt builder
├── ai_stub.py                # Deterministic offline stub matching the ai.py contract
├── test_ai.py                # Contract & integration test script for the AI layer
├── templates/
│   └── index.html            # Single-page ScamGym UI (start, phone simulator, reveal/X-ray)
├── static/
│   ├── app.js                # Frontend state, API client, phone UX, X-ray replay, ?mock=1 mode
│   └── style.css             # Dark high-contrast cyber training gym styling
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── .gitignore                # Ignores .env, venv/, .venv/, __pycache__/, *.pyc
├── PROMPT_Srijan_Backend.md  # Backend build specification
├── PROMPT_Yashas_AI.md       # AI layer build specification
└── PROMPT_Vinod_Frontend.md  # Frontend build specification
```

---

## Tech Stack

- **Backend:** Flask, PyMongo, `python-dotenv`
- **Database:** MongoDB (`sessions` collection, `serverSelectionTimeoutMS=2000`)
- **AI Layer:** `langchain-core`, `langchain-groq` (`ChatGroq`), `pydantic` (Groq LLM + `DEMO_MODE=1` scripted fallback)
- **Frontend:** Plain HTML, CSS, and JavaScript in `templates/index.html`, `static/app.js`, and `static/style.css` (supports `?mock=1` for offline UI testing)

---

## Setup & Running Locally

### 1. Create a virtual environment and install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your values:

```bash
cp .env.example .env
```

| Variable | Description | Default |
|---|---|---|
| `GROQ_API_KEY` | Groq API key used by `ChatGroq` in `ai.py` | *(empty)* |
| `LLM_MODEL` | Groq model identifier | `openai/gpt-oss-120b` |
| `MONGO_URI` | MongoDB connection URI | `mongodb://localhost:27017/scamgym` |
| `DEMO_MODE` | Set to `1` to use scripted caller/referee responses without calling Groq | `0` |

### 3. Seed sample data (optional)

Make sure MongoDB is running at `MONGO_URI`, then run:

```bash
python seed.py
```

This upserts 10 completed games (`seed-1` through `seed-10`) with varied `weak_tactic` values and scores so `/leaderboard` and `/stats` are populated. Running `seed.py` multiple times will not create duplicates.

### 4. Start the Flask server

```bash
python app.py
```

The server starts in debug mode on `http://localhost:5000` and logs whether `ai` or `ai_stub` was loaded.

---

## Scenarios & Scoring

### Scenarios

- **Scam:** `bank_scam` (Nova Bank e-KYC OTP scam), `job_scam` (BrightHire remote job fee scam)
- **Genuine:** `delivery_genuine` (SwiftShip prepaid parcel delivery), `bank_genuine` (Nova Bank card transaction alert)
- **Languages:** `"en"` (English) and `"hinglish"` (Hindi-English in Latin script)

### Allowed Manipulation Tactics

`Urgency`, `Fake authority`, `Fear`, `Reward bait`, `Secrecy`, `Sensitive info request`

(For genuine callers, `tactics` is always `[]` and `weak_tactic` is `null`.)

### Score Formula (computed in Python inside `referee()`)

- **Scam and player shared sensitive info** (OTP, PIN, password, card/bank details): **`0`**
- **Correct choice** (`block` for scam, `trust` for genuine): **`70`**, plus **`20`** if the player asked for proof, plus **`10`** if they shared nothing sensitive
- **Wrong choice**: **`20`**, plus **`10`** if the player asked for proof

---

## HTTP API

All JSON errors return `{"error": "<message>"}` with status:
- `400` — validation error
- `404` — unknown `session_id`
- `409` — wrong state (reply limit reached, reply after game finished, or `/result` before any player reply)
- `502` — AI failure
- `503` — database failure

| Method & Path | Request Body | Response (`200`) |
|---|---|---|
| `GET /` | — | Renders `templates/index.html` if present, otherwise `"frontend not ready"` |
| `POST /start` | `{"name": str (1-20), "language": "en" \| "hinglish"}` | `{"session_id", "caller_name", "first_message", "max_replies": 6}` |
| `POST /reply` | `{"session_id": str, "message": str (1-300)}` | `{"reply", "replies_used", "must_decide"}` (`must_decide` is `true` on the 6th reply) |
| `POST /result` | `{"session_id": str, "choice": "trust" \| "block"}` | `referee()` fields plus `{"rank", "messages"}` (requires >= 1 player reply; repeat calls return the saved result and ignore the new choice) |
| `GET /leaderboard` | — | `[{"name", "score"}]` (top 10 by best score per name) |
| `GET /stats` | — | `[{"tactic", "count"}]` (counts of `weak_tactic` across finished games) |

### Key Backend & AI Behaviors

- **No spoilers before `/result`:** `scenario` and `is_scam` are never returned to the client prior to `POST /result`.
- **Adaptive follow-up games:** `/start` excludes the player's previous scenario and carries over `weak_tactic` from their last finished game as `focus_tactic` for scam caller replies.
- **Atomic concurrency guards:** `/reply` reserves a slot and pushes the player message in a single atomic `find_one_and_update` (`status == "active"`, `replies_used < 6`), rolling both back if `caller_reply` fails. `/result` atomically writes where `result` is `null` and re-reads if another request saved first.

---

## Testing

### AI Layer Tests

```bash
DEMO_MODE=1 python test_ai.py
```

Runs `bank_scam` and `delivery_genuine` against scripted `gullible` and `prompt-injector` players and asserts the `referee()` output shape and contract rules (set `DEMO_MODE=0` with a valid `GROQ_API_KEY` in `.env` to test live Groq calls).
