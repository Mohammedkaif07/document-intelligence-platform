"""
citation/citation_engine.py
Builds structured citations from retrieved chunks.
"""

from utils.logger import logger


def build_citations(retrieved_chunks: list[dict], doc_name: str) -> list[dict]:
    citations = []
    for rank, chunk in enumerate(retrieved_chunks, start=1):
        excerpt = chunk["text"].strip().replace("\n", " ")
        if len(excerpt) > 300:
            excerpt = excerpt[:300] + "…"

        citations.append({
            "id":           f"[{rank}]",
            "doc_name":     doc_name,
            "chunk_number": chunk["chunk_index"] + 1,
            "chunk_index":  chunk["chunk_index"],
            "score":        chunk["score"],
            "excerpt":      excerpt,
        })

    logger.debug(f"Built {len(citations)} citations")
    return citations
