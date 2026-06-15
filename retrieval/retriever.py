"""
retrieval/retriever.py
Clean retrieval interface over ChromaDB.
"""

from embedding.embedder import embed_query
from vector_db.chroma_store import query_document
from backend.config import config
from utils.logger import logger


def retrieve(question: str, doc_id: str, top_k: int = None) -> list[dict]:
    top_k     = top_k or config.TOP_K_RETRIEVAL
    query_vec = embed_query(question)
    results   = query_document(query_vec, doc_id=doc_id, top_k=top_k)
    results.sort(key=lambda x: x["score"], reverse=True)
    logger.info(f"Retrieved {len(results)} chunks for question: '{question[:60]}…'")
    return results
