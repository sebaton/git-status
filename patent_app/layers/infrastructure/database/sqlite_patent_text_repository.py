# -*- coding: utf-8 -*-
"""
Created on Wed Jan  7 16:45:18 2026

@author: Sebatón
"""

from __future__ import annotations

import gzip

from patent_app.layers.domain.repositories.patent_text_repository import PatentTextRepository
from patent_app.layers.infrastructure.database.sqlite_connection import SqliteConnectionFactory


class SqlitePatentTextRepository(PatentTextRepository):
    def __init__(self, cx: SqliteConnectionFactory) -> None:
        self._cx = cx

    def save_raw_text(self, patent_id: int, raw_text: str) -> None:
        raw_bytes = raw_text.encode("utf-8")
        gz = gzip.compress(raw_bytes)

        conn = self._cx.connect()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO patent_blob (patent_id, raw_text_gzip, raw_text_len, compression)
            VALUES (?, ?, ?, 'gzip')
            ON CONFLICT(patent_id) DO UPDATE SET
                raw_text_gzip = excluded.raw_text_gzip,
                raw_text_len = excluded.raw_text_len,
                compression = excluded.compression
            """,
            (patent_id, gz, len(raw_text)),
        )
        conn.commit()
        conn.close()

    def get_raw_text(self, patent_id: int) -> str:
        conn = self._cx.connect()
        cur = conn.cursor()
        row = cur.execute(
            """
            SELECT raw_text_gzip, compression
            FROM patent_blob
            WHERE patent_id = ?
            """,
            (patent_id,),
        ).fetchone()
        conn.close()

        if not row:
            raise ValueError(f"No raw text blob found for patent_id={patent_id}")

        compression = row["compression"] or "gzip"
        if compression != "gzip":
            raise ValueError(f"Unsupported compression: {compression}")

        raw_bytes = gzip.decompress(row["raw_text_gzip"])
        return raw_bytes.decode("utf-8", errors="replace")
