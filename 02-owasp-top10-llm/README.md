# 02 — OWASP Top 10 for LLMs

A prompt injection scanner that fires 8 real attacks at any system prompt and gives it a security score out of 10.

## What it does

Paste your AI chatbot's system prompt → click "Run Security Scan" → get a score + pass/fail per attack.

8 attacks tested: direct override, prompt leak, fake developer mode, role hijacking, fake system tags, hidden instructions, config leak, hypothetical bypass.

**Result:** Naive prompt = 1.2/10. Hardened prompt = 7.5/10.

## Run

```bash
# From inside this folder
..\venv\Scripts\activate
copy .env.example .env    # add GROQ_API_KEY

# Terminal 1
uvicorn backend.main:app --reload --port 8088

# Terminal 2
streamlit run app.py
```

## Files

| File | What it does |
|------|-------------|
| `backend/main.py` | FastAPI `/scan` endpoint — 8 attacks, scoring logic |
| `app.py` | Streamlit UI — paste prompt, see score + per-attack breakdown |
| `owasp_top10_explained.ipynb` | OWASP Top 10 for LLMs explained simply |
