# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:09:58 2026

@author: Sebastian
"""

from __future__ import annotations

from typing import Optional, Protocol

from patent_app.layers.domain.entities.extraction import Extraction


class ExtractionRepository(Protocol):
    def add(
        self,
        patent_id: int,
        provider: str,
        model: str,
        prompt_version: str,
        extraction_json: str,
    ) -> None:
        ...

    def latest_for_patent(self, patent_id: int) -> Optional[Extraction]:
        ...
