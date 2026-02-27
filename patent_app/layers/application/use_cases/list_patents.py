# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:13:54 2026

@author: Sebastian
"""

from __future__ import annotations

from typing import List, Optional, Tuple

from patent_app.layers.domain.entities.patent import Patent
from patent_app.layers.domain.repositories.patent_repository import PatentRepository


class ListPatents:
    def __init__(self, repo: PatentRepository) -> None:
        self._repo = repo

    def execute(
        self,
        query: str = "",
        tag_filter: str = "",
        extracted: Optional[bool] = None,
    ) -> List[Tuple[Patent, int]]:
        return self._repo.list(query=query, tag_filter=tag_filter, extracted=extracted)
