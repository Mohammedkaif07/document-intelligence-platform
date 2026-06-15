"""
backend/config.py
Single source of truth for all configuration.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


class Config:
    ROOT_DIR      = Path(__file__).resolve().parent.parent
    DATA_DIR      = ROOT_DIR / "data"
    RAW_DIR       = DATA_DIR / "raw"
    PROCESSED_DIR = DATA_DIR / "processed"
    CHROMA_DIR    = Path(os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")).resolve()
    SQLITE_PATH   = Path(os.getenv("SQLITE_DB_PATH", "./data/insightflow.db")).resolve()

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL   = "gemini-2.5-flash"

    EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

    CHUNK_SIZE    = int(os.getenv("CHUNK_SIZE", 800))
    CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 100))

    CHROMA_COLLECTION = "insightflow_docs"
    TOP_K_RETRIEVAL   = 5

    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    APP_ENV   = os.getenv("APP_ENV", "development")

    @classmethod
    def ensure_dirs(cls):
        for d in [cls.DATA_DIR, cls.RAW_DIR, cls.PROCESSED_DIR, cls.CHROMA_DIR]:
            d.mkdir(parents=True, exist_ok=True)


config = Config()
config.ensure_dirs()
