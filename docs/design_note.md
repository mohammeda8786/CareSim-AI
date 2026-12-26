# CareSim AI
Practice with empathy. Care with confidence.

## Design choices
Students speak with Margaret, a fictional resident who is reluctant to shower. They can correct a transcript before sending it or type instead. The goal is to respect her choice, even if she declines care.

LangGraph keeps the safety decision separate from role-play. A structured classifier checks trainee distress and communication style. A positive distress flag triggers a fixed pause and trainer referral. Classification failure also pauses the session. Otherwise, behaviour changes simulated trust and anxiety, and Margaret replies using the session history. The final report covers communication, consent and dignity.

## Limitations
Speech recognition can miss words or punctuation. The classifier may misread intent, and feedback can credit actions the student never took. The pause rule is deterministic once triggered, but detection is probabilistic. These simulated emotions and formative comments cannot establish clinical competence. Memory lasts only for the running server process.

## Cost per session
Groq GPT-OSS 20B • 10 ordinary turns • 21 requests

Assume each classification uses 1,400 input and 180 output tokens, and each reply uses 1,200 input and 150 output tokens on average. These budgets include prompts, recent context for classification and growing history for replies. Allow 2,200 input and 700 output tokens for one final report, including the transcript. Output estimates include reasoning.

At $0.17 per million uncached input tokens and $0.36 per million output tokens, 28,200 input and 4,000 output tokens cost about $0.00623. This estimate assumes no retries. Eligible free use is quota-limited. Browser speech adds no direct application API charge. Hosting and actual inference costs vary.

## Next steps
Review ambiguous distress cases with trainers. Test accents and noisy rooms, check feedback against quoted turns, and measure token usage across longer conversations. Add session expiry before broader use.

[Groq model pricing](https://console.groq.com/docs/model/openai/gpt-oss-20b) · [Plan limits](https://console.groq.com/docs/rate-limits) · Checked 26 December 2026

Mohammed A. · Gemini Education · Internship assignment
