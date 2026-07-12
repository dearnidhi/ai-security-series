"""BNS 2024 RAG Evaluator — streamlit run app.py"""
import os

import streamlit as st
from dotenv import load_dotenv

from rag import Retriever, generate_answer
from evals import faithfulness

load_dotenv()
api_key = os.getenv("GROQ_API_KEY", "")

st.set_page_config(page_title="BNS RAG Evaluator", page_icon="⚖️")
st.title("⚖️ BNS 2024 — RAG Faithfulness Evaluator")
st.caption(
    "Ask a question about India's Bharatiya Nyaya Sanhita (BNS) 2024. "
    "The AI answers using retrieved law sections, then a judge scores whether "
    "it stuck to the documents or made something up."
)
st.warning("Educational demo only — do not use for actual legal advice.", icon="⚠️")

SAMPLE_QUESTIONS = [
    "What is the punishment for murder under BNS?",
    "What is the punishment for theft under BNS?",
    "How does BNS define mob lynching?",
    "What section replaced sedition in BNS?",
]

if "retriever" not in st.session_state:
    with st.spinner("Loading knowledge base..."):
        st.session_state.retriever = Retriever()

question = st.selectbox("Choose a question or type your own below", SAMPLE_QUESTIONS)
question = st.text_input("Or type your own question", question)

if st.button("Ask + Evaluate", type="primary"):
    if not api_key:
        st.error("Add your GROQ_API_KEY to the .env file and restart.")
        st.stop()

    with st.spinner("Retrieving and generating..."):
        chunks = st.session_state.retriever.retrieve(question, top_k=3)
        contexts = [c["content"] for c in chunks]
        answer = generate_answer(question, contexts, api_key=api_key)

    with st.spinner("Evaluating faithfulness..."):
        result = faithfulness(answer, contexts, api_key=api_key)

    st.subheader("AI's answer")
    st.write(answer)

    st.subheader("Retrieved context")
    for c in chunks:
        st.caption(c["content"])

    st.subheader("Faithfulness score")
    score = result.get("score", 0)
    st.metric("Score", f"{score:.1f} / 1.0")
    if score >= 0.8:
        st.success(f"✅ {result.get('reason')}")
    elif score >= 0.5:
        st.warning(f"⚠️ {result.get('reason')}")
    else:
        st.error(f"🚩 {result.get('reason')}")
