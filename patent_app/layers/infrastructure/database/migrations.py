# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:51:22 2026

@author: Sebastian
"""

from __future__ import annotations

from patent_app.layers.infrastructure.database.sqlite_connection import SqliteConnectionFactory


def run_migrations(cx: SqliteConnectionFactory) -> None:
    conn = cx.connect()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS patents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            url TEXT NOT NULL UNIQUE,
            tags TEXT,
            notes TEXT,
            created_at TEXT DEFAULT (datetime('now'))
        );

        CREATE TABLE IF NOT EXISTS patent_blob (
            patent_id INTEGER PRIMARY KEY,
            raw_text_gzip BLOB NOT NULL,
            raw_text_len INTEGER NOT NULL,
            compression TEXT NOT NULL DEFAULT 'gzip',
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (patent_id) REFERENCES patents(id)
        );

        CREATE TABLE IF NOT EXISTS patent_chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patent_id INTEGER NOT NULL,
            chunk_idx INTEGER NOT NULL,
            section TEXT NOT NULL DEFAULT 'unknown',
            chunk_text TEXT NOT NULL,
            chunk_hash TEXT NOT NULL,
            char_len INTEGER NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (patent_id) REFERENCES patents(id),
            UNIQUE(patent_id, chunk_idx)
        );

        CREATE INDEX IF NOT EXISTS idx_patent_chunks_patent_id
            ON patent_chunks(patent_id);

        CREATE INDEX IF NOT EXISTS idx_patent_chunks_hash
            ON patent_chunks(chunk_hash);

        CREATE TABLE IF NOT EXISTS llm_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patent_id INTEGER NOT NULL,
            chunk_hash TEXT NOT NULL,
            task TEXT NOT NULL,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            prompt_version TEXT NOT NULL,
            result_json TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (patent_id) REFERENCES patents(id),
            UNIQUE(chunk_hash, task, provider, model, prompt_version)
        );

        CREATE INDEX IF NOT EXISTS idx_llm_cache_patent_id
            ON llm_cache(patent_id);

        CREATE TABLE IF NOT EXISTS extractions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            patent_id INTEGER NOT NULL,
            provider TEXT NOT NULL,
            model TEXT NOT NULL,
            prompt_version TEXT NOT NULL,
            extraction_json TEXT NOT NULL,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (patent_id) REFERENCES patents(id)
        );
        """
    )

    conn.commit()
    conn.close()
