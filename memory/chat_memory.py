"""
memory/chat_memory.py
Conversation memory backed by Streamlit session_state.
"""

from datetime import datetime


def init_memory():
    import streamlit as st
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []


def add_turn(question: str, answer: str, citations: list[dict], confidence: float):
    import streamlit as st
    st.session_state.chat_history.append({
        "question":   question,
        "answer":     answer,
        "citations":  citations,
        "confidence": confidence,
        "timestamp":  datetime.utcnow().isoformat(),
    })


def get_history() -> list[dict]:
    import streamlit as st
    return st.session_state.get("chat_history", [])


def clear_memory():
    import streamlit as st
    st.session_state.chat_history = []


def history_as_context(max_turns: int = 3) -> str:
    history = get_history()[-max_turns:]
    if not history:
        return ""
    lines = []
    for turn in history:
        lines.append(f"Q: {turn['question']}")
        lines.append(f"A: {turn['answer'][:200]}…")
    return "\n".join(lines)
