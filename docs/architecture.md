# How CareSim AI handles a conversation

The application runs as a React client and one FastAPI process. A session ID identifies one fictional conversation. It is an identifier, not proof of identity.

## System architecture

```mermaid
flowchart LR
  T[Student] -->|speech| R[Browser recognition]
  R -->|editable draft| UI[React and Vite]
  T -->|typing| UI
  UI -->|JSON over HTTP| API[FastAPI routes]
  API --> S[Session service]
  S --> G[LangGraph]
  G <--> M[InMemorySaver]
  S --> F[Feedback service and cache]
  G --> L[LangChain chat models]
  F --> L
  L --> P[Groq / Ollama / Gemini]
  API -->|reply or report| UI
  UI -->|Margaret only| V[Browser speech synthesis]
  V --> T
```

### Voice and transport

The browser starts recognition only after a student selects Speak. The hook uses continuous English recognition (en-IN), shows interim results and reconstructs the draft from all current segments. Finish or a browser stop leaves text for review. Cancel discards the recording. No model rewrites the draft. Text entry works independently.

The API service posts submitted text, never an audio recording. The browser implementation may use an online speech service. For Margaret, the hook prefers an available British English voice, requests a slower rate and allows playback to be stopped. Recording is disabled during playback. The animated bars reflect application state, not microphone levels.

A request reference prevents duplicate turns. Pause and end supersede an in-flight chat, cancel speech and ignore stale results. A failed chat leaves the UI stopped because the server may already have processed it. These client safeguards cannot undo work already accepted by the server.

### API and provider boundary

FastAPI validates request bodies with Pydantic. The service creates UUIDs, locks each session during turns and completion, and stores its latest state. Starting seeds a fixed greeting without model inference. The public response schema omits prompts, behaviour reasons and emotional parameters.

LangChain creates separate model clients for classification, resident dialogue and feedback. All use the selected backend provider. Groq GPT-OSS 20B is the default. Ollama and Gemini are alternatives. Classification and feedback use structured outputs validated against Pydantic models. The health route reports configuration and does not call a provider.

## LangGraph workflow

```mermaid
flowchart TD
  Start([New student turn]) --> C[Classify last student message]
  C --> R{Route in priority order}
  R -->|Classification failed| F[Fixed technical pause]
  R -->|Trainee distress| D[Fixed pause and trainer referral]
  R -->|Otherwise| E[Update simulated emotions]
  E --> M[Generate Margaret reply]
  M -->|Empty or exception| F
  M -->|Valid| A[Append reply and increment turn count]
  D --> End([Return to session service])
  F --> End
  A --> End
```

**Why a graph?** A single role-play prompt would ask the same generation to recognise distress, decide whether to stop, maintain the character and respond. Here a separate router can skip generation entirely. Engineers can test the pause path, state updates and dialogue independently. The model still decides the classification, so a missed distress signal remains possible.

The classifier receives up to seven recent messages, including the current student turn. It distinguishes the student’s own distress from references to Margaret or hypothetical situations. Classification failure takes precedence over distress, which takes precedence over ordinary dialogue. The distress node returns fixed supportive text directing the student to their trainer. No trainer is contacted automatically.

The simulation starts at trust 40 and anxiety 30. Both values are clamped to 0–100. These are fictional parameters for shaping language. They do not measure health, competence or consent.

| Behaviour | Trust change | Anxiety change |
|---|---:|---:|
| Respectful | +10 | −5 |
| Patient | +10 | −10 |
| Rushed | −10 | +15 |
| Forceful | −20 | +25 |
| Apologetic | +5 | −5 |
| Neutral | 0 | 0 |

Margaret receives her character instructions, the updated parameters and the conversation so far. Her prompt preserves her right to refuse regardless of trust. LangGraph merges messages with `add_messages` and uses the session UUID as the checkpoint thread ID. The session service enforces lifecycle restrictions outside the graph.

## Session lifecycle

```mermaid
stateDiagram-v2
  [*] --> Active: start
  Active --> Active: successful turn
  Active --> Paused: manual pause, distress or processing failure
  Active --> Completed: end
  Paused --> Completed: end
  Paused --> Paused: repeated pause
  Completed --> Completed: cached end
```

Paused and completed sessions reject chat. There is no resume operation. A new run creates another UUID. Completion marks the session closed before feedback generation. The feedback service excludes the final distress message when flagged, then checks for assessable student messages. It returns unavailable feedback if none remain or generation fails. A successful report contains three narrative assessments, strengths, improvements and overall guidance. Repeated end requests return the cached result.

Session dictionaries, locks, checkpoints and reports reside in process memory without expiry. Ending a session does not erase its transcript. Restarting the server discards that memory. Multiple workers would have independent stores. Use fictional data and a single process for this prototype.
