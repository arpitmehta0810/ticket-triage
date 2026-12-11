# Ticket Triage Assistant

LLM-powered customer support ticket triage. Paste a ticket or upload a CSV and get category, priority (P1-P4), sentiment, routing team, SLA deadline and a drafted first reply. Dashboard shows volume by category and urgency.

**Live demo:** https://ticket-triage-hppe.onrender.com (free tier: first load after idle takes ~30-50s)

## Features
- One Gemini prompt returns strict JSON, validated with Pydantic, retried on malformed output
- Single ticket or CSV upload (id, subject, body)
- Filters by category, priority and team; editable/copyable replies
- Dashboard (Chart.js) and SQLite storage
- Accuracy tab runs 20 hand-labeled tickets
- PII masking (card/email/phone) before the LLM call
- Prompt-injection detection, low-confidence tickets flagged for human review
- Rule-based fallback if the LLM fails

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # then put your Gemini key in .env
uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000

## Environment variables
| Name | Purpose |
|---|---|
| GEMINI_API_KEY | Google AI Studio key (never committed) |
| GEMINI_MODEL | Model name, e.g. gemini-3.5-flash-lite |
| MAX_INPUT_CHARS | Max ticket length (default 2000) |

## API
| Endpoint | Purpose |
|---|---|
| GET /api/health | Health check |
| POST /api/triage | Triage one ticket |
| POST /api/triage/csv | Triage a CSV (max 100 rows, 1MB) |
| POST /api/samples | Load 40 sample tickets |
| GET /api/tickets | List/filter tickets |
| GET /api/stats | Dashboard data |
| GET /api/export | Export CSV (formula-injection safe) |
| GET/POST /api/eval | Run/read accuracy evaluation |
| POST /api/reset | Clear data |

## Accuracy (20 hand-labeled tickets)
| Run | Category | Priority exact | Fallback used |
|---|---|---|---|
| First run | 95% | 90% | 9 (inflated by keyword fallback) |
| LLM only | 90% | 75% | 0 |
| After calibration examples | 100% | 95% | 0 |

Honest caveat: calibration examples were taken from failures on the same 20 tickets, so the final number is optimistic. Next step is validating on fresh unseen tickets.

## Limitations
- Free-tier Render: slow cold start, SQLite resets on restart
- Small test set (20)
- Gemini rate limits, so concurrency is 2
- No authentication

## Deploy
Render Blueprint using `render.yaml`. Set GEMINI_API_KEY in Render > Environment.

## Project map
| File | Role |
|---|---|
| app/main.py | API endpoints (the "head chef") |
| app/triage.py | Pipeline: truncate, injection check, mask PII, LLM, fallback, SLA |
| app/security.py | PII masking and prompt-injection detection |
| app/llm.py | Gemini prompt, JSON output, retry and backoff |
| app/schemas.py | Pydantic models, team routing table, SLA hours |
| app/rules.py | Keyword fallback when the LLM fails |
| app/db.py | SQLite storage, filters, dashboard stats |
| app/evaluate.py | Accuracy test on 20 labeled tickets |
| static/index.html | Frontend UI and Chart.js dashboard |
| data/ | Labeled tickets and 40 AI-generated samples |
