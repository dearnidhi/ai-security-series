# 06 — LLM Evaluator

A RAG pipeline over India's BNS 2024 law + a faithfulness evaluator that checks if the AI's answer is actually supported by the retrieved context.

## What it does

1. User picks a question
2. RAG retrieves relevant BNS sections
3. Groq generates an answer
4. LLM judge scores: **faithfulness** — did the answer stick to the context, or did it hallucinate?

Also includes a simple AI Answer Grader (separate FastAPI + Streamlit app).

## Run the RAG evaluator

```bash
..\venv\Scripts\activate
copy .env.example .env    # add GROQ_API_KEY
streamlit run app.py
```

## Run the simple grader

```bash
# Terminal 1
uvicorn backend.main:app --reload --port 8091

# Terminal 2
streamlit run grader_app.py
```

## Files

| File | What it does |
|------|-------------|
| `rag.py` | Load BNS catalog, retrieve context, generate answer |
| `evals.py` | Faithfulness metric — LLM judge based |
| `app.py` | Streamlit UI — pick question, see answer + faithfulness score |
| `backend/main.py` | FastAPI `/grade` endpoint for simple grader |
| `grader_app.py` | Simple AI Answer Grader UI |
| `notebook/bns_eval_basics.ipynb` | Learn the faithfulness metric with examples |
| `code_walkthrough_explained.ipynb` | File-by-file code walkthrough |
