# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:11:01 2026

@author: Sebastian
"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional, Tuple

from patent_app.layers.domain.entities.patent import Patent, PatentCreate, PatentUpdate
from patent_app.layers.infrastructure.database.sqlite_connection import SqliteConnectionFactory


class SqlitePatentRepository:
    def __init__(self, cx: SqliteConnectionFactory) -> None:
        self._cx = cx

    def create(self, data: PatentCreate) -> int:
        conn = self._cx.connect()
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO patents (title, url, tags, notes)
            VALUES (?, ?, ?, ?)
            """,
            (data.title, data.url, data.tags, data.notes),
        )
        conn.commit()
        pid = int(cur.lastrowid)
        conn.close()
        return pid

    def update(self, patent_id: int, data: PatentUpdate) -> None:
        conn = self._cx.connect()
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE patents
            SET title = ?, url = ?, tags = ?, notes = ?
            WHERE id = ?
            """,
            (data.title, data.url, data.tags, data.notes, patent_id),
        )
        conn.commit()
        conn.close()

    def get(self, patent_id: int) -> Optional[Patent]:
        conn = self._cx.connect()
        cur = conn.cursor()
        row = cur.execute(
            """
            SELECT id, title, url, tags, notes, created_at
            FROM patents
            WHERE id = ?
            """,
            (patent_id,),
        ).fetchone()
        conn.close()

        if not row:
            return None

        return Patent(
            id=int(row["id"]),
            title=row["title"] or "",
            url=row["url"] or "",
            tags=row["tags"] or "",
            notes=row["notes"] or "",
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def list(
        self,
        query: str = "",
        tag_filter: str = "",
        extracted: Optional[bool] = None,
    ) -> List[Tuple[Patent, int]]:
        conn = self._cx.connect()
        cur = conn.cursor()

        sql = """
        SELECT
            p.id, p.title, p.url, p.tags, p.notes, p.created_at,
            (SELECT COUNT(1) FROM extractions e WHERE e.patent_id = p.id) AS extraction_count
        FROM patents p
        WHERE 1=1
        """
        params: list = []

        if query.strip():
            sql += " AND (p.title LIKE ? OR p.notes LIKE ?)"
            like = f"%{query.strip()}%"
            params.extend([like, like])

        if tag_filter.strip():
            sql += " AND p.tags LIKE ?"
            params.append(f"%{tag_filter.strip()}%")

        if extracted is True:
            sql += " AND (SELECT COUNT(1) FROM extractions e WHERE e.patent_id = p.id) > 0"
        elif extracted is False:
            sql += " AND (SELECT COUNT(1) FROM extractions e WHERE e.patent_id = p.id) = 0"

        sql += " ORDER BY p.created_at DESC"

        rows = cur.execute(sql, params).fetchall()
        conn.close()

        out: List[Tuple[Patent, int]] = []
        for r in rows:
            out.append(
                (
                    Patent(
                        id=int(r["id"]),
                        title=r["title"] or "",
                        url=r["url"] or "",
                        tags=r["tags"] or "",
                        notes=r["notes"] or "",
                        created_at=datetime.fromisoformat(r["created_at"]),
                    ),
                    int(r["extraction_count"]),
                )
            )
        return out
