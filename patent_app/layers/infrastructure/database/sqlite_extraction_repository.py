# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:11:32 2026

@author: Sebastian
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from patent_app.layers.domain.entities.extraction import Extraction
from patent_app.layers.infrastructure.database.sqlite_connection import SqliteConnectionFactory


class SqliteExtractionRepository:
    def __init__(self, cx: SqliteConnectionFactory) -> None:
        self._cx = cx

    def add(
        self,
        patent_id: int,
        provider: str,
        model: str,
        prompt_version: str,
        extraction_json: str,
    ) -> None:
        conn = self._cx.connect()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO extractions (patent_id, provider, model, prompt_version, extraction_json)
            VALUES (?, ?, ?, ?, ?)
            """,
            (patent_id, provider, model, prompt_version, extraction_json),
        )
        conn.commit()
        conn.close()

    def latest_for_patent(self, patent_id: int) -> Optional[Extraction]:
        conn = self._cx.connect()
        cur = conn.cursor()
        row = cur.execute(
            """
            SELECT * FROM extractions
            WHERE patent_id=?
            ORDER BY created_at DESC
            LIMIT 1
            """,
            (patent_id,),
        ).fetchone()
        conn.close()

        if not row:
            return None

        return Extraction(
            id=int(row["id"]),
            patent_id=int(row["patent_id"]),
            provider=row["provider"],
            model=row["model"],
            prompt_version=row["prompt_version"],
            extraction_json=row["extraction_json"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
