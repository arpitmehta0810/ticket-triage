# Design Decisions

- **FastAPI**: async, automatic validation, Pydantic built in, easy docs.
- **Pydantic + Literal types**: LLM output must match exact categories/priorities or it is rejected and retried.
- **One prompt, strict JSON**: one call per ticket is cheaper and simpler. JSON mime type with temperature 0 for consistency.
- **Retry with re-prompt hint**: on validation failure the error is fed back to the model. API errors back off with sleep.
- **Rule-based fallback**: if the LLM is down, tickets still get triaged (confidence 0.35, flagged for review).
- **Team routing in code, not LLM**: deterministic, auditable, and the LLM cannot invent teams.
- **SLA from priority in code**: P1=1h, P2=4h, P3=24h, P4=72h.
- **PII masking before the LLM**: card/email/phone are not sent to a third party.
- **Prompt-injection guard**: ticket is wrapped in tags and treated as data. Injection attempts are detected and flagged.
- **Input limit (2000 chars)**: controls cost and abuse.
- **SQLite**: zero setup, enough for a demo. Postgres for production.
- **Vanilla JS + Chart.js**: no build step, single static file.
- **Secrets**: key in env var only, .env gitignored, .env.example committed.
- **Concurrency 2 + longer backoff**: my change after seeing Gemini rate limits inflate accuracy via the fallback.
- **Calibration examples**: added from eval mistakes. Caveat: teaching to the test.

## Improvements
Validate on unseen tickets, auth, Postgres, async queue for big CSVs, human feedback loop to retrain examples.
