# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:14:14 2026

@author: Sebastian
"""

from __future__ import annotations

from patent_app.layers.application.services.extraction_service import ExtractionService


class ExtractPatent:
    def __init__(self, svc: ExtractionService) -> None:
        self._svc = svc

    def execute(self, patent_id: int, provider: str) -> None:
        self._svc.extract_and_store(patent_id=patent_id, provider=provider)
