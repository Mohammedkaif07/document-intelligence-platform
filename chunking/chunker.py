"""
chunking/chunker.py
Splits cleaned text into overlapping chunks.
"""

from backend.config import config
from utils.logger import logger


def chunk_text(text: str) -> list[str]:
    size    = config.CHUNK_SIZE
    overlap = config.CHUNK_OVERLAP
    words   = text.split()

    if not words:
        return []

    chunks, start = [], 0
    while start < len(words):
        end   = min(start + size, len(words))
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start += size - overlap

    logger.info(f"Chunked into {len(chunks)} chunks (size={size}, overlap={overlap})")
    return chunks
