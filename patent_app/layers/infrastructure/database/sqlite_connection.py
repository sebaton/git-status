# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:10:18 2026

@author: Sebastian
"""

from __future__ import annotations

import sqlite3
from pathlib import Path


class SqliteConnectionFactory:
    def __init__(self, db_path: Path) -> None:
        self._db_path = db_path
        self._db_path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path)
        conn.row_factory = sqlite3.Row
        return conn
