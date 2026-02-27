# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:09:15 2026

@author: Sebastian
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Extraction:
    id: int
    patent_id: int
    provider: str
    model: str
    prompt_version: str
    extraction_json: str
    created_at: datetime
