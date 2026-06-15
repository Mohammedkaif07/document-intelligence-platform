"""
vector_db/chroma_store.py
ChromaDB with document isolation via doc_id metadata.
Every query filters by WHERE doc_id = current doc only.
"""

import hashlib
import chromadb
from backend.config import config
from utils.logger import logger

_client = chromadb.PersistentClient(path=str(config.CHROMA_DIR))


def _collection():
    return _client.get_or_create_collection(
        name=config.CHROMA_COLLECTION,
        metadata={"hnsw:space": "cosine"},
    )


def make_doc_id(filename: str) -> str:
    return hashlib.md5(filename.encode()).hexdigest()


def store_document(chunks: list[str], embeddings: list[list[float]], doc_name: str) -> str:
    col    = _collection()
    doc_id = make_doc_id(doc_name)

    try:
        existing = col.get(where={"doc_id": doc_id})
        if existing["ids"]:
            col.delete(ids=existing["ids"])
            logger.info(f"Deleted {len(existing['ids'])} stale chunks for {doc_name}")
    except Exception:
        pass

    ids       = [f"{doc_id}__chunk_{i}" for i in range(len(chunks))]
    metadatas = [{"doc_id": doc_id, "doc_name": doc_name, "chunk_index": i} for i in range(len(chunks))]

    col.add(ids=ids, embeddings=embeddings, documents=chunks, metadatas=metadatas)
    logger.info(f"Stored {len(chunks)} chunks for '{doc_name}' (doc_id={doc_id[:8]}…)")
    return doc_id


def query_document(query_embedding: list[float], doc_id: str, top_k: int = None) -> list[dict]:
    col   = _collection()
    top_k = top_k or config.TOP_K_RETRIEVAL

    results = col.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        where={"doc_id": doc_id},
        include=["documents", "metadatas", "distances"],
    )

    output = []
    if not results["ids"] or not results["ids"][0]:
        return output

    for i in range(len(results["ids"][0])):
        score = round(1 - results["distances"][0][i], 4)
        output.append({
            "chunk_index": results["metadatas"][0][i]["chunk_index"],
            "text":        results["documents"][0][i],
            "score":       score,
        })

    logger.debug(f"Retrieved {len(output)} chunks for doc_id={doc_id[:8]}…")
    return output


def list_documents() -> list[dict]:
    col  = _collection()
    meta = col.get(include=["metadatas"])["metadatas"]
    seen = {}
    for m in meta:
        seen[m["doc_id"]] = m["doc_name"]
    return [{"doc_id": k, "doc_name": v} for k, v in seen.items()]


def reset_all():
    _client.delete_collection(config.CHROMA_COLLECTION)
    logger.warning("ChromaDB collection wiped")
