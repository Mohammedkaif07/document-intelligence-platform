"""
embedding/embedder.py
Generates embeddings via SentenceTransformers.
Model loaded once at module level.
"""

from sentence_transformers import SentenceTransformer
from backend.config import config
from utils.logger import logger

_model = SentenceTransformer(config.EMBEDDING_MODEL)
logger.info(f"Embedding model loaded: {config.EMBEDDING_MODEL}")


def embed_chunks(chunks: list[str]) -> list[list[float]]:
    vectors = _model.encode(chunks, convert_to_numpy=True, show_progress_bar=False)
    logger.debug(f"Embedded {len(chunks)} chunks")
    return [v.tolist() for v in vectors]


def embed_query(query: str) -> list[float]:
    vector = _model.encode([query], convert_to_numpy=True, show_progress_bar=False)
    return vector[0].tolist()
