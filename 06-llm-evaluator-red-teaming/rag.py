"""The RAG part: load documents, retrieve relevant ones, generate an answer."""

import json
import os
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding
from groq import Groq

ROOT = Path(__file__).resolve().parent
EMBEDDING_MODEL = "BAAI/bge-small-en-v1.5"
GENERATOR_MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = (
    "You are a legal information assistant for India's Bharatiya Nyaya Sanhita (BNS) 2024. "
    "Answer the user's question using ONLY the provided context. "
    "If the context does not contain the answer, say so plainly instead of guessing. "
    "Keep answers concise and factual."
)


def load_catalog() -> list[dict]:
    with open(ROOT / "data" / "catalog.json", encoding="utf-8") as f:
        return json.load(f)


def load_goldens() -> list[dict]:
    with open(ROOT / "goldens.json", encoding="utf-8") as f:
        return json.load(f)


def _cosine_sim(query_vec: np.ndarray, matrix: np.ndarray) -> np.ndarray:
    query_norm = query_vec / np.linalg.norm(query_vec)
    matrix_norm = matrix / np.linalg.norm(matrix, axis=1, keepdims=True)
    return matrix_norm @ query_norm


class Retriever:
    def __init__(self):
        self.model = TextEmbedding(model_name=EMBEDDING_MODEL)
        self.catalog = load_catalog()
        texts = [f"{entry['title']}. {entry['content']}" for entry in self.catalog]
        self.matrix = np.array(list(self.model.embed(texts)))

    def embed_query(self, text: str) -> np.ndarray:
        return next(iter(self.model.embed([text])))

    def retrieve(self, query: str, top_k: int = 3) -> list[dict]:
        query_vec = self.embed_query(query)
        scores = _cosine_sim(query_vec, self.matrix)
        ranked_idx = np.argsort(scores)[::-1][:top_k]
        return [{**self.catalog[i], "score": float(scores[i])} for i in ranked_idx]


def generate_answer(question: str, contexts: list[str], api_key: str | None = None) -> str:
    client = Groq(api_key=api_key or os.environ["GROQ_API_KEY"])
    context_block = "\n\n".join(f"- {c}" for c in contexts)
    response = client.chat.completions.create(
        model=GENERATOR_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Context:\n{context_block}\n\nQuestion: {question}"},
        ],
        temperature=0.2,
    )
    return response.choices[0].message.content
