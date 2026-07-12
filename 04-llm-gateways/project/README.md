# Multi-Model Chatbot API

FastAPI chatbot that routes through a **LiteLLM gateway** using two **Groq** models — `llama-3.3-70b-versatile` (primary) and `llama-3.1-8b-instant` (fallback). Retries, timeout, fallback, and caching all happen in `app/gateway.py` — the API routes never know which model answered.

## Setup

```bash
pip install -r requirements.txt
```

Add your free Groq key to the `.env` file at the repo root (`../.env`):

```
GROQ_API_KEY=gsk_...
```

Get a free key: https://console.groq.com/keys

## Run

```bash
uvicorn app.main:app --reload
```

## Endpoints

| Endpoint | Method | What it does |
| --- | --- | --- |
| `/health` | GET | Liveness check |
| `/chat` | POST `{"message": "..."}` | Returns reply, model actually used, and estimated cost |
| `/chat/stream` | POST `{"message": "..."}` | Streams the reply token-by-token |

## What the gateway does (`app/gateway.py`)

- **Fallback** — if the 70b model fails, automatically retries on the 8b model
- **Retries** — up to 2 attempts per model before falling back
- **Timeout** — 10s hard limit per request
- **Cooldown** — a failing model is skipped for 5s before being retried
- **Caching** — identical non-streaming prompts are served from cache, $0 cost
