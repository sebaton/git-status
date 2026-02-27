# -*- coding: utf-8 -*-
"""
Created on Wed Jan  7 16:46:00 2026

@author: Sebaton
"""

from __future__ import annotations

import hashlib
from typing import List, Tuple

from patent_app.layers.domain.repositories.patent_chunk_repository import PatentChunkRepository
from patent_app.layers.infrastructure.database.sqlite_connection import SqliteConnectionFactory


class SqlitePatentChunkRepository(PatentChunkRepository):
    def __init__(self, cx: SqliteConnectionFactory) -> None:
        self._cx = cx

    def replace_chunks(self, patent_id: int, chunks: List[Tuple[int, str, str]]) -> None:
        conn = self._cx.connect()
        cur = conn.cursor()

        cur.execute("DELETE FROM patent_chunks WHERE patent_id = ?", (patent_id,))

        for chunk_idx, section, chunk_text in chunks:
            chunk_hash = hashlib.sha256(chunk_text.encode("utf-8")).hexdigest()
            cur.execute(
                """
                INSERT INTO patent_chunks (patent_id, chunk_idx, section, chunk_text, chunk_hash, char_len)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (patent_id, chunk_idx, section, chunk_text, chunk_hash, len(chunk_text)),
            )

        conn.commit()
        conn.close()
