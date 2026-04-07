from __future__ import annotations

import asyncio
import sqlite3
from pathlib import Path

from ..models import QuestionAnswerPair

DB_PATH = Path(__file__).parent / "interview.db"

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS question_pool (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    company     TEXT NOT NULL,
    role        TEXT NOT NULL,
    difficulty  TEXT NOT NULL,
    question    TEXT NOT NULL,
    answer      TEXT NOT NULL,
    created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
"""

_CREATE_INDEX = """
CREATE INDEX IF NOT EXISTS idx_pool_key
ON question_pool (company, role, difficulty);
"""


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _sync_init_db() -> None:
    with _connect() as conn:
        conn.execute(_CREATE_TABLE)
        conn.execute(_CREATE_INDEX)
        conn.commit()

async def init_db() -> None:
    await asyncio.to_thread(_sync_init_db)


def _normalize(value: str) -> str:
    return value.strip().lower()


def _sync_fetch(company: str, role: str, difficulty: str) -> list[sqlite3.Row]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT question, answer FROM question_pool "
            "WHERE company = ? AND role = ? AND difficulty = ? "
            "ORDER BY id",
            (_normalize(company), _normalize(role), _normalize(difficulty)),
        ).fetchall()
    return rows


async def fetch_questions(
    company: str, role: str, difficulty: str
) -> list[QuestionAnswerPair]:
    rows = await asyncio.to_thread(_sync_fetch, company, role, difficulty)
    return [QuestionAnswerPair(question=row["question"], answer=row["answer"]) for row in rows]


async def store_questions(
    company: str, role: str, difficulty: str, questions: list[QuestionAnswerPair]
) -> None:
    rows = [
        (_normalize(company), _normalize(role), _normalize(difficulty), q.question, q.answer)
        for q in questions
    ]
    def _sync_store() -> None:
        with _connect() as conn:
            conn.executemany(
                "INSERT INTO question_pool (company, role, difficulty, question, answer) "
                "VALUES (?, ?, ?, ?, ?)",
                rows,
            )
            conn.commit()

    await asyncio.to_thread(_sync_store)
