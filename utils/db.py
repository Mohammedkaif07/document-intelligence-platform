"""
utils/db.py
SQLite storage — tracks documents, queries, analytics.
"""

import sqlite3
from datetime import datetime
from backend.config import config
from utils.logger import logger


def _connect():
    conn = sqlite3.connect(str(config.SQLITE_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS documents (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                pages       INTEGER,
                chunks      INTEGER,
                uploaded_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS queries (
                id            TEXT PRIMARY KEY,
                doc_id        TEXT NOT NULL,
                question      TEXT NOT NULL,
                answer        TEXT,
                confidence    REAL,
                response_time REAL,
                chunks_used   INTEGER,
                asked_at      TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS chunks_retrieved (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                query_id    TEXT NOT NULL,
                chunk_index INTEGER,
                score       REAL
            );
        """)
    logger.info("SQLite DB initialised")


def insert_document(doc_id, name, pages, chunks):
    with _connect() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO documents VALUES (?,?,?,?,?)",
            (doc_id, name, pages, chunks, datetime.utcnow().isoformat())
        )


def insert_query(query_id, doc_id, question, answer, confidence, response_time, chunks_used, retrieved_chunks):
    with _connect() as conn:
        conn.execute(
            "INSERT INTO queries VALUES (?,?,?,?,?,?,?,?)",
            (query_id, doc_id, question, answer, confidence,
             response_time, chunks_used, datetime.utcnow().isoformat())
        )
        for c in retrieved_chunks:
            conn.execute(
                "INSERT INTO chunks_retrieved (query_id, chunk_index, score) VALUES (?,?,?)",
                (query_id, c.get("chunk_index"), c.get("score"))
            )


def get_analytics():
    with _connect() as conn:
        docs     = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        queries  = conn.execute("SELECT COUNT(*) FROM queries").fetchone()[0]
        avg_rt   = conn.execute("SELECT AVG(response_time) FROM queries").fetchone()[0]
        avg_conf = conn.execute("SELECT AVG(confidence) FROM queries").fetchone()[0]
    return {
        "total_documents":   docs,
        "total_queries":     queries,
        "avg_response_time": round(avg_rt or 0, 3),
        "avg_confidence":    round(avg_conf or 0, 1),
    }


def get_recent_queries(limit=20):
    with _connect() as conn:
        rows = conn.execute(
            """SELECT q.id, q.question, q.confidence, q.response_time,
                      q.asked_at, d.name as doc_name
               FROM queries q JOIN documents d ON q.doc_id = d.id
               ORDER BY q.asked_at DESC LIMIT ?""",
            (limit,)
        ).fetchall()
    return [dict(r) for r in rows]
