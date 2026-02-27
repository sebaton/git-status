# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:14:35 2026

@author: Sebastian
"""

from __future__ import annotations

import json
from typing import Any, Dict, List

from patent_app.layers.domain.repositories.extraction_repository import ExtractionRepository
from patent_app.layers.domain.repositories.patent_repository import PatentRepository


class ComparePatents:
    def __init__(self, patent_repo: PatentRepository, extraction_repo: ExtractionRepository) -> None:
        self._patent_repo = patent_repo
        self._extraction_repo = extraction_repo

    def execute(self, patent_ids: List[int]) -> List[Dict[str, Any]]:
        rows: List[Dict[str, Any]] = []
        for pid in patent_ids:
            p = self._patent_repo.get(pid)
            ex = self._extraction_repo.latest_for_patent(pid)
            data = json.loads(ex.extraction_json) if ex else {}

            rows.append(
                {
                    "id": pid,
                    "title": p.title if p else "",
                    "organism": (data.get("organism") or {}).get("name", ""),
                    "product_type": (data.get("product") or {}).get("type", ""),
                    "strategies": ", ".join((data.get("induction_strategy") or {}).get("strategies", []) or []),
                    "mode": (data.get("cultivation") or {}).get("mode", ""),
                    "duration": (data.get("cultivation") or {}).get("duration", ""),
                    "confidence": (data.get("evidence") or {}).get("confidence", ""),
                    "extracted": "yes" if ex else "no",
                }
            )
        return rows
