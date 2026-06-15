# Document Intelligence Platform 🔍
### Production RAG — AI Document Intelligence System

> Upload business documents → ask questions → get grounded answers with citations → generate business insights.

---

## Architecture

```
PDF Upload → PyMuPDF → Cleaner → Chunker → SentenceTransformers
     → ChromaDB (isolated by doc_id) → Retriever → Gemini 2.5 Flash
     → Citation Builder → Business Insights → Analytics Dashboard
```

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Streamlit |
| PDF Parsing | PyMuPDF |
| Embeddings | SentenceTransformers (all-MiniLM-L6-v2) |
| Vector DB | ChromaDB (persistent, document-isolated) |
| LLM | Google Gemini 2.5 Flash |
| Storage | SQLite |
| Logging | Loguru |

## Quickstart

```bash
git clone https://github.com/your-username/document-intelligence-platform
cd document-intelligence-platform

python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac/Linux

pip install -r requirements.txt

copy .env.example .env       # Windows
# cp .env.example .env       # Mac/Linux

# Add your GEMINI_API_KEY to .env

streamlit run app/main.py
```

## Features

- ✅ PDF upload and text extraction (PyMuPDF)
- ✅ Text cleaning and chunking with overlap
- ✅ Semantic embeddings (SentenceTransformers)
- ✅ ChromaDB vector storage with document isolation
- ✅ Grounded answer generation (Gemini 2.5 Flash)
- ✅ Rule-based fallback when API unavailable
- ✅ Source citations with chunk references and scores
- ✅ Conversation memory (session-scoped)
- ✅ Business insight generation
- ✅ Analytics dashboard
- ✅ SQLite query tracking

## Docker

```bash
docker build -f deployment/Dockerfile -t document-intelligence-platform .
docker run -p 8501:8501 --env-file .env document-intelligence-platform
```
