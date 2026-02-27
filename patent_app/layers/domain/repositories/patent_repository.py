# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:09:34 2026

@author: Sebastian
"""

from __future__ import annotations

from typing import List, Optional, Protocol, Tuple

from patent_app.layers.domain.entities.patent import Patent, PatentCreate, PatentUpdate


class PatentRepository(Protocol):
    def create(self, data: PatentCreate) -> int:
        ...

    def update(self, patent_id: int, data: PatentUpdate) -> None:
        ...

    def get(self, patent_id: int) -> Optional[Patent]:
        ...

    def list(
        self,
        query: str = "",
        tag_filter: str = "",
        extracted: Optional[bool] = None,
    ) -> List[Tuple[Patent, int]]:
        """
        Returns (Patent, extraction_count).
        """
        ...
