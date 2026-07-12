# 03 — Guardrails

4 types of guardrails for AI apps — all in one file, with a demo notebook.

## What's covered

| Guardrail | What it does |
|-----------|-------------|
| InputGuardrail | Checks user input BEFORE the AI sees it — blocks injection, harmful keywords, PII |
| OutputGuardrail | Checks AI response BEFORE the user sees it — blocks harmful content, PII leaks |
| TopicalGuardrail | Keeps the AI on-topic — blocks off-topic questions |
| AgenticGuardrail | Controls which tools an AI agent can use — blocks high-risk actions |

## Files

| File | What it does |
|------|-------------|
| `guardrails.py` | All 4 guardrail classes in one file |
| `guardrail_demo.ipynb` | Interactive demo — run each guardrail with examples |

## Run

No backend needed — just open the notebook:

```bash
# From inside this folder
..\venv\Scripts\activate
jupyter notebook guardrail_demo.ipynb
```
