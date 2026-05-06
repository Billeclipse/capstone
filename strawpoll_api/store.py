from __future__ import annotations

import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class PollError(Exception):
    """Base class for domain-level poll errors."""


class ValidationError(PollError):
    """Raised when client input is not valid."""


class PollNotFound(PollError):
    """Raised when a poll id does not exist."""


class OptionNotFound(PollError):
    """Raised when an option id does not exist for a poll."""


class PollStore:
    def __init__(self, database_path: str = ":memory:") -> None:
        self.database_path = database_path
        if database_path != ":memory:":
            Path(database_path).parent.mkdir(parents=True, exist_ok=True)

        self._conn = sqlite3.connect(database_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        self._setup()

    def close(self) -> None:
        self._conn.close()

    def create_poll(self, question: str, options: list[str]) -> dict[str, Any]:
        clean_question, clean_options = self._validate_poll(question, options)
        poll_id = uuid.uuid4().hex
        created_at = datetime.now(timezone.utc).isoformat()

        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO polls (id, question, created_at) VALUES (?, ?, ?)",
                (poll_id, clean_question, created_at),
            )
            self._conn.executemany(
                """
                INSERT INTO options (id, poll_id, text, position)
                VALUES (?, ?, ?, ?)
                """,
                [
                    (uuid.uuid4().hex, poll_id, option, position)
                    for position, option in enumerate(clean_options)
                ],
            )

        return self.get_poll(poll_id)

    def get_poll(self, poll_id: str) -> dict[str, Any]:
        with self._lock:
            poll = self._conn.execute(
                "SELECT id, question, created_at FROM polls WHERE id = ?",
                (poll_id,),
            ).fetchone()
            if poll is None:
                raise PollNotFound(f"Poll '{poll_id}' was not found.")

            option_rows = self._conn.execute(
                """
                SELECT id, text, votes
                FROM options
                WHERE poll_id = ?
                ORDER BY position ASC
                """,
                (poll_id,),
            ).fetchall()

        return {
            "id": poll["id"],
            "question": poll["question"],
            "created_at": poll["created_at"],
            "options": [
                {"id": row["id"], "text": row["text"], "votes": row["votes"]}
                for row in option_rows
            ],
        }

    def vote(self, poll_id: str, option_id: str) -> dict[str, Any]:
        if not option_id or not isinstance(option_id, str):
            raise ValidationError("option_id is required.")

        with self._lock, self._conn:
            poll_exists = self._conn.execute(
                "SELECT 1 FROM polls WHERE id = ?",
                (poll_id,),
            ).fetchone()
            if poll_exists is None:
                raise PollNotFound(f"Poll '{poll_id}' was not found.")

            updated = self._conn.execute(
                """
                UPDATE options
                SET votes = votes + 1
                WHERE poll_id = ? AND id = ?
                """,
                (poll_id, option_id),
            )
            if updated.rowcount == 0:
                raise OptionNotFound(f"Option '{option_id}' was not found.")

        return self.get_poll(poll_id)

    def get_results(self, poll_id: str) -> dict[str, Any]:
        return self.get_poll(poll_id)

    def _setup(self) -> None:
        with self._conn:
            self._conn.execute("PRAGMA foreign_keys = ON")
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS polls (
                    id TEXT PRIMARY KEY,
                    question TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS options (
                    id TEXT PRIMARY KEY,
                    poll_id TEXT NOT NULL,
                    text TEXT NOT NULL,
                    votes INTEGER NOT NULL DEFAULT 0,
                    position INTEGER NOT NULL,
                    FOREIGN KEY (poll_id) REFERENCES polls(id) ON DELETE CASCADE
                )
                """
            )

    def _validate_poll(
        self,
        question: str,
        options: list[str],
    ) -> tuple[str, list[str]]:
        if not isinstance(question, str) or not question.strip():
            raise ValidationError("question is required.")

        if len(question.strip()) > 240:
            raise ValidationError("question must be 240 characters or fewer.")

        if not isinstance(options, list):
            raise ValidationError("options must be a list.")

        clean_options = []
        for option in options:
            if not isinstance(option, str) or not option.strip():
                raise ValidationError("each option must be non-empty text.")
            cleaned = option.strip()
            if len(cleaned) > 80:
                raise ValidationError("each option must be 80 characters or fewer.")
            clean_options.append(cleaned)

        if len(clean_options) < 2:
            raise ValidationError("a poll needs at least two options.")
        if len(clean_options) > 10:
            raise ValidationError("a poll can have at most ten options.")

        normalized = [option.lower() for option in clean_options]
        if len(normalized) != len(set(normalized)):
            raise ValidationError("poll options must be unique.")

        return question.strip(), clean_options
