# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:08:35 2026

@author: Sebastian
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Patent:
    id: int
    title: str
    url: str
    tags: str
    notes: str
    created_at: datetime


@dataclass(frozen=True)
class PatentCreate:
    title: str
    url: str = ""
    tags: str = ""
    notes: str = ""


@dataclass(frozen=True)
class PatentUpdate:
    title: str
    url: str = ""
    tags: str = ""
    notes: str = ""
