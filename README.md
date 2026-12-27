# CareSim AI

**Practice with empathy. Care with confidence.**

A voice-based caregiver training prototype for the Gemini Education internship assignment. Created by **Mohammed A.**

[One-page design note](docs/design_note.pdf) · [Accessible text](docs/design_note.md) · [Architecture](docs/architecture.md) · [Test results](docs/test_results.md)

## Why this scenario?

A caregiver can complete a task and still overlook the resident’s wishes. CareSim AI gives students a way to rehearse a difficult conversation before discussing it with a trainer.

Margaret is a fictional 82-year-old resident with mild memory difficulties. She is reluctant to shower today. The student can explore what worries her, offer alternatives and accept a refusal. Success does not require persuading her to shower.

| Learning objective | What to practise |
|---|---|
| Communication | Ask an open question, listen and let Margaret set the pace. |
| Consent | Ask before helping and respect her decision to wait or decline. |
| Dignity | Consider privacy, comfort and independence. |

## Walkthrough

![Scenario briefing with Margaret's fictional portrait and the three learning objectives](docs/screenshots/briefing.jpg)

1. Select **Start Simulation**. Read Margaret’s greeting or listen to the browser voice.
2. Select **Speak**, allow microphone access, then select **Finish**. Correct the transcript if necessary and send it. You can also type. Use fictional information only.
3. Explore a concern over several turns. Margaret remembers earlier messages within the session. Pressure can increase resistance. A respectful approach still leaves her free to decline.
4. **Pause session** permanently stops role-play for that session. A trainee distress flag also stops dialogue and displays a trainer referral. **End session** requests feedback.
5. Review the narrative feedback with a trainer. **Start New Session** returns to the briefing for an independent conversation.

| Conversation | Formative report |
|---|---|
| [![Conversation with Margaret](docs/screenshots/simulation.jpg)](docs/screenshots/simulation.jpg) | [![Example of the completed session report](docs/screenshots/feedback.jpg)](docs/screenshots/feedback.jpg) |

These screenshots come from a local run with fictional text. Margaret’s portrait is generated. Replies and feedback vary between runs.

## Technology and architecture

React, Vite and Lucide React provide the interface. Browser Web Speech APIs handle recognition and synthesis. FastAPI and Pydantic validate the API boundary. LangChain connects the selected model to a LangGraph workflow. Groq serves `openai/gpt-oss-20b` by default.

```mermaid
flowchart LR
  Voice[Browser speech APIs] <--> UI[React client]
  UI <-->|JSON| API[FastAPI]
  API --> S[Session service]
  S --> G[LangGraph workflow]
  G <--> M[In-memory checkpoints]
  S --> F[Feedback service]
  G --> L[LangChain]
  F --> L
  L --> P[Groq, Ollama or Gemini]
```

See the [workflow and lifecycle diagrams](docs/architecture.md) for routing, memory boundaries and failure handling.

```text
backend/
  app/
    api/       config.py   core/       main.py
    prompts/   schemas/    services/   workflow/
  tests/                 Regression modules and offline tests
  .env.example           Server configuration template
  requirements.txt       Direct Python dependencies
frontend/
  src/                   Components, voice hook, assets and API service
  public/                Favicon
  .env.example           Public API base URL
  package.json           Vite scripts and dependencies
  package-lock.json      npm lockfile
docs/                    Architecture, design note, test results and screenshots
requirements.txt         Includes backend/requirements.txt
```

## Local setup

Use Python 3.14, Node.js 24 with npm, and a current desktop browser. The tested environment used Windows, Python 3.14.0 and Node.js 24.12.0. The default provider needs internet access and a [Groq API key](https://console.groq.com/keys). Commands below use PowerShell from the repository root. Keep both terminals open.

### 1. Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Set `GROQ_API_KEY` in **backend/.env** using your editor. Keep `LLM_PROVIDER=groq` and `GROQ_MODEL=openai/gpt-oss-20b` for the assessed configuration. Start the API from the same terminal.

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open [health](http://127.0.0.1:8000/api/v1/health) to check the active provider and model. This endpoint does not validate the API key. [Interactive API documentation](http://127.0.0.1:8000/docs) is available on the same server.

### 2. Frontend

In a second terminal from the repository root, run

```powershell
cd frontend
npm.cmd ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Visit [CareSim AI](http://127.0.0.1:5173). For subsequent runs, repeat only the Uvicorn and Vite startup commands in their respective directories. If a port is occupied, stop the old instance or update both the URL and the origin allowlist.

### Configuration and browser requirements

- **Server** — [backend/.env.example](backend/.env.example) lists the supported settings. Uvicorn takes its bind address and port from the command above. Editing `HOST` and `PORT` alone does not reconfigure the CLI.
- **Client** — `VITE_API_URL=http://127.0.0.1:8000/api/v1` is public. For a different host, change it before building, set the backend’s `CORS_ORIGINS` JSON list to the exact frontend origins and restart the services. Keep provider credentials out of Vite.
- **Ollama** — run Ollama locally, run `ollama pull qwen2.5:7b-instruct-q4_K_M`, then set `LLM_PROVIDER=ollama`. Check the base URL, context size and timeout in the template. The model must support structured outputs.
- **Gemini** — set `LLM_PROVIDER=gemini`, `GOOGLE_API_KEY` and an account-supported `GEMINI_MODEL`. The template uses [Gemini 3.8 Flash](https://aistudio.google.com/docs/models/gemini-3.8-flash). Alternative providers were not evaluated for response quality in this run.
- **Speech** — try Chrome or Edge with microphone access and working speakers or headphones. Use a local loopback address for development or HTTPS for remote access. Availability varies by browser, device and network. If recognition fails, type instead. If synthesis is unavailable, read the transcript.

### Model traffic and quotas

A normal turn requires two model calls. LangGraph classifies the trainee first and only calls Margaret after a valid, non-distressed result. Start, manual pause, emotion updates and fixed safety responses use no model calls. Ending a session with eligible trainee messages generates one cached report. The browser shares identical in-flight requests and permits a fresh submission once the first settles.

The classifier reads the last seven messages. Margaret keeps the latest eight messages in native roles on long conversations and receives earlier text as compact speaker/text pairs after twelve messages. Full history stays in LangGraph. Feedback uses the chronological transcript excluding a final distressed or unclassified turn. Long sessions still consume more tokens and can exceed a provider budget.

| Backend setting | Default | Purpose |
|---|---|---|
| `GROQ_RPM`, `GROQ_TPM` | 30, 8000 | Requests and estimated total tokens per rolling minute |
| `GEMINI_RPM`, `GEMINI_TPM` | 5, 8000 | Independent Gemini limits for primary or fallback use |
| `CLASSIFIER_MAX_TOKENS` | 384 | Structured safety and behaviour output |
| `MARGARET_MAX_TOKENS` | 256 | Short resident response |
| `FEEDBACK_MAX_TOKENS` | 768 | Structured report |
| `LLM_MAX_RETRIES` | 2 | Extra attempts per hosted provider per node, allowed range 0 to 3 |
| `LLM_MAX_WAIT_SECONDS` | 8 | Cumulative retry sleep per provider per node, separate from the 20-second attempt timeout |
| `GROQ_FALLBACK_TO_GEMINI` | false | Allow sending the same node input and conversation context to Google |

Set limits below your actual account and model quotas, leaving room for other clients. These defaults are examples. Run a single worker because sessions, cooldowns and counters live in one process. A lock protects admission across threads. Each attempt reserves estimated input (UTF-8 size, schema and framing) plus the output ceiling. Reported total usage replaces the reservation. Missing usage and failed attempts retain their reservation for the minute. Provider tokenization, daily limits and other clients can still cause 429s.

Only the application retries hosted calls. For HTTP 408, 429, 500, 502, 503, 504 and transport failures it uses exponential backoff starting at 0.5 seconds plus up to 0.25 seconds of jitter. A Retry-After date or delay sets the minimum wait. Long delays stop retries and preserve the provider cooldown. Local quota exhaustion immediately tries eligible fallback or fails safely.

To opt in, set `LLM_PROVIDER=groq`, `GROQ_FALLBACK_TO_GEMINI=true`, `GOOGLE_API_KEY` and a supported `GEMINI_MODEL` in the backend environment and restart. Only temporary failures or quota exhaustion trigger fallback. Authentication errors and malformed or truncated outputs fail closed. Both providers use the same node schema. If classification or resident generation fails, the session pauses. Feedback failure returns `feedback_available=false`.

The app logs provider, node, request count, token usage and numeric error status without prompts, responses, keys or session IDs. Counts are process totals per hosted provider. Unknown usage is marked explicitly. Keep third-party debug logging and external tracing disabled when handling sensitive data.

## HTTP API

All session routes accept JSON. Use the UUID returned by start as `session_id`. No API key belongs in browser requests.

| Method and route | Request | Successful response |
|---|---|---|
| GET `/` | None | Welcome message and documentation path |
| GET `/api/v1/health` | None | Status, application, version, active provider and model |
| POST `/api/v1/session/start` | `{}` | 201 with session ID, status, greeting and speaker |
| POST `/api/v1/session/chat` | `session_id`, `message` (1–1,500 characters, nonblank) | 200 with reply, speaker, status, turn count and distress flag |
| POST `/api/v1/session/pause` | `session_id` | 200 with paused state and system message |
| POST `/api/v1/session/end` | `session_id` | 200 with completed state, `feedback_available` and `feedback` |

Reports contain `communication`, `consent`, `dignity`, `strengths`, `improvements` and `overall_feedback`. Ending twice returns the cached report. Unknown sessions return 404. Chat after pause or completion and pause after completion return 409. Invalid bodies return 422. A safety or model failure can return HTTP 200 with `status=paused`. Check the status before continuing.

## Safety and privacy

This educational prototype provides formative practice only. It is unsuitable for clinical assessment, real patient information or public deployment.

- Recognition may use an online browser service. CareSim sends submitted text to the backend, where hosted models receive conversation context. Use fictional details even when testing.
- A distress indication bypasses Margaret and displays fixed guidance to speak with a trainer. The application does not notify a trainer. Classification or generation failure stops the dialogue. Manual pause remains available.
- Session data and cached reports stay in the single server process until restart. There is no expiry, authentication or persistent database. A session ID alone does not protect access. Keep the demo local.
- Do not share private environment files, recordings, console logs or the entire working directory. Use the files selected by Git.

## Verification

From the configured backend directory, run

```powershell
.\.venv\Scripts\python.exe -m tests.test_emotion
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tests.test_api
.\.venv\Scripts\python.exe -m tests.test_classifier
```

The first two commands use no model inference. The last two use the configured provider and may consume quota. The API suite uses an in-process FastAPI client. No separate server is required. The offline suite simulates HTTP responses through both provider adapters and tests concurrent quotas, fallback, safety routing, memory and feedback. From the frontend directory run `node --test src/services/api.test.js`, `npm.cmd run lint` and `npm.cmd run build`. See [observed results and manual checks](docs/test_results.md).

## Estimated cost

Ten normal student turns and one report use 21 model calls. At [Groq’s GPT-OSS 20B rates](https://console.groq.com/docs/model/openai/gpt-oss-20b), the [design note](docs/design_note.md) estimates **US$0.00623** for 28,200 uncached input and 4,000 output tokens. This historical planning estimate predates prompt compaction. Use the new usage logs to measure current consumption. [Free usage has limits](https://console.groq.com/docs/rate-limits). Browser speech has no direct application API fee. Hosting, retries, longer history and actual output can change costs.

## Limitations and next steps

Recognition can mishear words and punctuation. Classification can misread intent, and generated feedback sometimes makes unsupported claims. Review the transcript with a trainer. Long conversations increase context size, cost and response time. Next steps include trainer-reviewed distress examples, accent and noise testing, evidence-linked feedback, session expiry and measured token budgets.

**Author** — Mohammed A.
