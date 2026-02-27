# -*- coding: utf-8 -*-
"""
Created on Thu Jan  8 11:04:55 2026

@author: Usuario

SQLite implementation for llm_cache.
"""

from __future__ import annotations

from typing import Optional

from patent_app.layers.infrastructure.database.sqlite_connection import (
    SqliteConnectionFactory,
)


class SqliteLlmCacheRepository:
    def __init__(self, cx: SqliteConnectionFactory) -> None:
        self._cx = cx

    def get(
        self,
        chunk_hash: str,
        task: str,
        provider: str,
        model: str,
        prompt_version: str,
    ) -> Optional[str]:
        conn = self._cx.connect()
        cur = conn.cursor()
        row = cur.execute(
            """
            SELECT result_json
            FROM llm_cache
            WHERE chunk_hash = ?
              AND task = ?
              AND provider = ?
              AND model = ?
              AND prompt_version = ?
            """,
            (chunk_hash, task, provider, model, prompt_version),
        ).fetchone()
        conn.close()

        if not row:
            return None
        return row["result_json"]

    def upsert(
        self,
        patent_id: int,
        chunk_hash: str,
        task: str,
        provider: str,
        model: str,
        prompt_version: str,
        result_json: str,
    ) -> None:
        conn = self._cx.connect()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO llm_cache (patent_id, chunk_hash, task, provider, model, prompt_version, result_json)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(chunk_hash, task, provider, model, prompt_version) DO UPDATE SET
                patent_id = excluded.patent_id,
                result_json = excluded.result_json
            """,
            (patent_id, chunk_hash, task, provider, model, prompt_version, result_json),
        )
        conn.commit()
        conn.close()
