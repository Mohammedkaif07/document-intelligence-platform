"""
app/main.py
Document Intelligence Platform — Main Streamlit Application
Complete pipeline: Upload → Extract → Clean → Chunk → Embed → Store → Retrieve → Generate → Cite → Insights
"""

import sys
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import streamlit as st

from backend.config           import config
from utils.db                 import init_db, insert_document, insert_query, get_analytics, get_recent_queries
from utils.logger             import logger
from ingestion.pdf_loader     import load_pdf
from ingestion.cleaner        import clean_text
from chunking.chunker         import chunk_text
from embedding.embedder       import embed_chunks
from vector_db.chroma_store   import store_document, make_doc_id
from retrieval.retriever      import retrieve
from generation.generator     import generate_answer
from citation.citation_engine import build_citations
from memory.chat_memory       import init_memory, add_turn, get_history, clear_memory
from insights.decision_engine import generate_insights

# ── Init ──────────────────────────────────────────────────────────────────────
init_db()

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Document Intelligence Platform",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
  .block-container { padding-top: 3.5rem; }
  header[data-testid="stHeader"] { display: none; }

  .answer-box {
    background: #1e293b;
    color: #f1f5f9;
    border-left: 4px solid #3b82f6;
    border-radius: 6px;
    padding: 1rem 1.2rem;
    margin: 0.5rem 0 1rem 0;
    line-height: 1.6;
  }
  .conf-high   { color: #22c55e; font-weight: 700; }
  .conf-medium { color: #f59e0b; font-weight: 700; }
  .conf-low    { color: #ef4444; font-weight: 700; }

  .citation-card {
    background: #1e293b;
    color: #e2e8f0;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 0.7rem 1rem;
    margin-bottom: 0.5rem;
    font-size: 0.86rem;
  }
  .cite-id   { font-weight: 700; color: #60a5fa; }
  .cite-snip { color: #94a3b8; font-style: italic; margin-top: 0.3rem; }

  .insight-card {
    background: #14532d;
    color: #dcfce7;
    border-left: 4px solid #22c55e;
    border-radius: 6px;
    padding: 0.7rem 1rem;
    margin-bottom: 0.5rem;
    font-size: 0.9rem;
  }
</style>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────────
init_memory()
for k, v in {"doc_id": None, "doc_name": None, "processed": False, "chunks": []}.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🔍 Document Intelligence")
    st.caption("Production RAG Platform")
    st.divider()

    st.header("📂 Upload Document")
    uploaded = st.file_uploader("Upload a PDF", type=["pdf"])

    if uploaded:
        if st.button("⚙️ Process Document", use_container_width=True, type="primary"):
            with st.status("Processing document…", expanded=True) as status:
                st.write("📄 Extracting text…")
                pdf_data = load_pdf(uploaded)

                st.write("🧹 Cleaning…")
                clean = clean_text(pdf_data["full_text"])

                st.write("✂️ Chunking…")
                chunks = chunk_text(clean)

                st.write("🔢 Embedding…")
                embeddings = embed_chunks(chunks)

                st.write("💾 Storing in ChromaDB…")
                doc_id = store_document(chunks, embeddings, uploaded.name)

                insert_document(doc_id, uploaded.name, pdf_data["pages"], len(chunks))

                st.session_state.doc_id    = doc_id
                st.session_state.doc_name  = uploaded.name
                st.session_state.processed = True
                st.session_state.chunks    = chunks
                clear_memory()

                status.update(label="✅ Document ready!", state="complete")

    st.divider()
    if st.session_state.processed:
        st.success(f"**Active:** {st.session_state.doc_name}")
        st.caption(f"Chunks: {len(st.session_state.chunks)} | doc_id: `{st.session_state.doc_id[:8]}…`")
        if st.button("🗑️ Clear document", use_container_width=True):
            for k in ["doc_id", "doc_name", "processed", "chunks"]:
                st.session_state[k] = None if k not in ["processed", "chunks"] else (False if k == "processed" else [])
            clear_memory()
            st.rerun()
    else:
        st.info("No document loaded.")

# ── Main tabs ─────────────────────────────────────────────────────────────────
tab_qa, tab_insights, tab_history, tab_analytics = st.tabs([
    "💬 Ask Questions", "💡 Insights", "📜 History", "📊 Analytics"
])

# ── TAB 1: Q&A ────────────────────────────────────────────────────────────────
with tab_qa:
    st.subheader("Ask a Question")

    if not st.session_state.processed:
        st.info("👈 Upload and process a PDF to begin.")
        st.stop()

    question = st.text_input(
        "Your question",
        placeholder="e.g. What was the total revenue in 2025?",
        label_visibility="collapsed",
    )

    col1, col2 = st.columns([1, 6])
    ask = col1.button("Ask", type="primary", use_container_width=True)

    if ask and question.strip():
        t0       = time.time()
        query_id = str(uuid.uuid4())

        with st.spinner("Retrieving and generating answer…"):
            chunks    = retrieve(question, st.session_state.doc_id)
            result    = generate_answer(question, chunks, st.session_state.doc_name)
            citations = build_citations(chunks, st.session_state.doc_name)
            elapsed   = round(time.time() - t0, 2)

        add_turn(question, result["answer"], citations, result["confidence"])
        insert_query(
            query_id, st.session_state.doc_id, question,
            result["answer"], result["confidence"], elapsed,
            len(chunks), chunks,
        )

        conf  = result["confidence"]
        c_cls = "conf-high" if conf >= 70 else ("conf-medium" if conf >= 40 else "conf-low")
        label = "High" if conf >= 70 else ("Medium" if conf >= 40 else "Low")

        st.markdown(
            f"""<div class="answer-box">
                {result['answer']}
                <br><br>
                <span class="{c_cls}">Confidence: {conf:.0f}% ({label})</span>
                &nbsp;·&nbsp;
                <span style="color:#64748b; font-size:0.82rem;">
                    ⏱ {elapsed}s &nbsp;|&nbsp; method: {result['method']} &nbsp;|&nbsp; {len(chunks)} chunks
                </span>
            </div>""",
            unsafe_allow_html=True,
        )

        if citations:
            st.subheader("📌 Sources")
            for c in citations:
                st.markdown(
                    f"""<div class="citation-card">
                        <span class="cite-id">{c['id']}</span>
                        &nbsp;<b>{c['doc_name']}</b>
                        &nbsp;·&nbsp; Chunk {c['chunk_number']}
                        &nbsp;·&nbsp; Score: {c['score']}
                        <div class="cite-snip">"{c['excerpt']}"</div>
                    </div>""",
                    unsafe_allow_html=True,
                )

        with st.expander("🔎 Raw Retrieved Chunks", expanded=False):
            for c in chunks:
                st.markdown(f"**Chunk {c['chunk_index']+1}** — score `{c['score']}`")
                st.text(c["text"][:500])
                st.divider()

    elif ask:
        st.warning("Please enter a question.")

# ── TAB 2: Insights ───────────────────────────────────────────────────────────
with tab_insights:
    st.subheader("💡 Business Insights")

    if not st.session_state.processed:
        st.info("Upload a document to generate insights.")
    else:
        if st.button("Generate Insights", type="primary"):
            with st.spinner("Analysing document…"):
                sample = retrieve("key findings risks opportunities revenue summary", st.session_state.doc_id, top_k=5)
                insights = generate_insights(sample, st.session_state.doc_name)

            st.markdown(f"**Document:** {st.session_state.doc_name}")
            for insight in insights:
                st.markdown(f'<div class="insight-card">💡 {insight}</div>', unsafe_allow_html=True)

# ── TAB 3: History ────────────────────────────────────────────────────────────
with tab_history:
    st.subheader("📜 Conversation History")
    history = get_history()

    if not history:
        st.info("No questions asked yet in this session.")
    else:
        if st.button("Clear History"):
            clear_memory()
            st.rerun()

        for i, turn in enumerate(reversed(history), 1):
            with st.expander(f"Q{i}: {turn['question'][:80]}", expanded=(i == 1)):
                st.markdown(f"**Q:** {turn['question']}")
                st.markdown(f"**A:** {turn['answer']}")
                st.caption(f"Confidence: {turn['confidence']:.0f}% | {turn['timestamp'][:19]}")

# ── TAB 4: Analytics ─────────────────────────────────────────────────────────
with tab_analytics:
    st.subheader("📊 Analytics")
    stats = get_analytics()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Documents Uploaded", stats["total_documents"])
    c2.metric("Questions Asked",    stats["total_queries"])
    c3.metric("Avg Response Time",  f"{stats['avg_response_time']}s")
    c4.metric("Avg Confidence",     f"{stats['avg_confidence']:.0f}%")

    st.divider()
    st.subheader("Recent Queries")
    recent = get_recent_queries(20)
    if recent:
        import pandas as pd
        df = pd.DataFrame(recent)[["asked_at", "doc_name", "question", "confidence", "response_time"]]
        df["asked_at"] = df["asked_at"].str[:19]
        df.columns     = ["Time", "Document", "Question", "Confidence %", "Response Time (s)"]
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No queries recorded yet.")
