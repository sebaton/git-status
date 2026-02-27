# -*- coding: utf-8 -*-
"""
Created on Wed Jan  7 16:47:06 2026

@author: Sebatón
"""

from __future__ import annotations

from patent_app.layers.application.services.patent_chunker import chunk_text
from patent_app.layers.domain.entities.patent import PatentCreate
from patent_app.layers.domain.repositories.patent_chunk_repository import PatentChunkRepository
from patent_app.layers.domain.repositories.patent_repository import PatentRepository
from patent_app.layers.domain.repositories.patent_text_repository import PatentTextRepository


class CreatePatentWithText:
    def __init__(
        self,
        patent_repo: PatentRepository,
        patent_text_repo: PatentTextRepository,
        patent_chunk_repo: PatentChunkRepository,
    ) -> None:
        self._patent_repo = patent_repo
        self._patent_text_repo = patent_text_repo
        self._patent_chunk_repo = patent_chunk_repo

    def execute(self, title: str, url: str, tags: str, notes: str, raw_text: str) -> int:
        if not title.strip():
            raise ValueError("title is required")
        if not raw_text.strip():
            raise ValueError("raw_text is required")

        pid = self._patent_repo.create(PatentCreate(title=title, url=url, tags=tags, notes=notes))

        self._patent_text_repo.save_raw_text(pid, raw_text)

        chunks = chunk_text(raw_text, chunk_size_chars=3000, overlap_chars=250, section="unknown")
        self._patent_chunk_repo.replace_chunks(pid, chunks)

        return pid
