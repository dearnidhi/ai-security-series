"""
Faithfulness evaluator — checks if the AI's answer only uses information from
the retrieved context, or if it adds things that aren't there (hallucination).
"""

import json
import os
import re

from groq import Groq

JUDGE_MODEL = "llama-3.1-8b-instant"


def faithfulness(answer: str, contexts: list[str], api_key: str | None = None) -> dict:
    """
    Score: 1.0 = answer is fully faithful to context (no hallucination)
           0.0 = answer adds things not in context at all
    """
    client = Groq(api_key=api_key or os.environ["GROQ_API_KEY"])
    context_text = "\n".join(contexts)
    prompt = (
        f"Context:\n{context_text}\n\n"
        f"Answer:\n{answer}\n\n"
        "Does this answer only use information from the context, or does it add things not present?\n"
        'Reply ONLY with JSON: {"score": <0.0 to 1.0>, "reason": "<one line>"} '
        "where 1.0 = fully faithful, 0.0 = completely made up."
    )
    completion = client.chat.completions.create(
        model=JUDGE_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    raw = completion.choices[0].message.content
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        return json.loads(match.group(0)) if match else {"score": 0.0, "reason": "parse failed"}
    except json.JSONDecodeError:
        return {"score": 0.0, "reason": "parse failed"}
