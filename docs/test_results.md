# CareSim AI verification record

**26 December 2026 · Windows · Python 3.14.0 · Node.js 24.12.0 · Groq GPT-OSS 20B**

These checks cover the prototype’s behaviour in a small set of fictional scenarios. They do not establish clinical validity, distress detection reliability or suitability for independent assessment.

## Latest repository preparation run

| Check | Observed outcome |
|---|---|
| Live classifier | **15/15 passed** against the configured Groq model. The script checks expected distress, behaviour where specified and successful classification. |
| FastAPI regression | **10/10 passed** using FastAPI TestClient and live model calls. The single normal chat in this run took **1.16 s**. This excludes browser speech and real HTTP transport to FastAPI. |
| Emotion script | Passed the sequence of six behaviour updates, bounds, distress handler and technical failure checks. |
| Offline unit tests | **5/5 passed** with provider calls replaced by test doubles. Covered emotional context, blank generation, session memory isolation, distress and classifier timeout, and pause/end restrictions. |
| Browser walkthrough | Captured the [briefing](screenshots/briefing.jpg), [conversation](screenshots/simulation.jpg) and [report](screenshots/feedback.jpg) from the running application with fictional typed input. One initial capture timed out waiting 20 seconds for a reply. A fresh run completed. |
| Backend health | Local HTTP endpoint reported `groq` and `openai/gpt-oss-20b` as a single provider/model pair. This checks configuration only. |
| Python setup | Module compilation, template parsing, pip dependency check and installation dry run passed in the existing environment. A clean Python download and install was not verified. |
| Frontend setup | Lockfile dry run, isolated npm installation, production build and lint passed. The isolated lint run needed the repository’s frontend .gitignore to exclude dependencies. |
| Design note | One A4 page, rendered and visually checked. |

### What the regressions verify

The ten API checks exercise health, start, ordinary chat, personal distress, blocked chat after pause, completion with feedback, repeated end, blocked chat after completion, manual pause on an independent session and an unknown ID. The live classifier fixtures cover greetings, consent, patience, urgency, coercion, apology, personal overwhelm and references to Margaret’s distress.

**Content review finding.** In the live API regression the trainee offered a warm towel and then reported distress. The report credited the trainee with acknowledging Margaret’s gratitude. The transcript contains no such acknowledgement. A well-formed response can still contain unsupported feedback. Review evidence with a trainer.

### Reproduction

Follow the [setup instructions](../README.md) first. From the backend directory with the configured environment, run

```powershell
.\.venv\Scripts\python.exe -m tests.test_emotion
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tests.test_api
.\.venv\Scripts\python.exe -m tests.test_classifier
```

The unit suite deliberately simulates an empty response and a classifier timeout. Error logs for those cases are expected. For offline discovery without a Groq key, select Ollama for that PowerShell process with `$env:LLM_PROVIDER = "ollama"`. No running model is needed for the five unit tests. Use a fresh terminal with the configured provider for the two live modules. They can incur charges and are subject to quotas. Neither live suite runs automatically under unittest discovery.

From the frontend directory, run `npm.cmd ci`, `npm.cmd run build` and `npm.cmd run lint`.

## Historical development results

The following figures were supplied from earlier development. They are separate from the run above and are not latency guarantees.

| Earlier measurement | Result |
|---|---:|
| GPT-OSS 20B classifier | 15/15 |
| FastAPI regression | 10/10 |
| Normal LangGraph response, mean of seven turns | 1.73 s |
| Single Groq generation | 0.73 s |
| FastAPI chat response | 1.29 s |
| Distress intervention | 0.66 s |

During earlier UI verification, Chromium tests exercised simulated speech recognition and synthesis events, permission denial, cancellation, unsupported voice input, late responses, duplicate sends and layouts from 320 to 1,440 pixels wide. A live model conversation recalled a fictional name, resisted pressure and stopped after trainee distress. Those browser checks did not measure physical microphone capture or audible voice quality.

## Remaining manual checks

1. Try a complete spoken sentence with a pause midway. Check the draft for omitted words and inconsistent punctuation. Correct it before sending and verify that playback does not start recording.
2. Test permission denial, headphones, different accents and normal room noise on the presentation device. Confirm typing remains available.
3. Compare asking about Margaret’s anxiety with expressing personal inability to continue. Check for a trainer referral only in the appropriate case. Behavioural classifications can vary between runs.
4. Compare every feedback claim against the transcript. Confirm that refusal is respected and that a distress-only session has no invented assessment.
5. Verify any alternative provider and model separately before demonstrating it. Test with fictional details only.
