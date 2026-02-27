# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:13:20 2026

@author: Sebastian
"""

from __future__ import annotations

from patent_app.layers.domain.entities.patent import PatentCreate
from patent_app.layers.domain.repositories.patent_repository import PatentRepository


class CreatePatent:
    def __init__(self, repo: PatentRepository) -> None:
        self._repo = repo

    def execute(self, data: PatentCreate) -> int:
        if not data.title.strip():
            raise ValueError("title is required")
        return self._repo.create(data)
