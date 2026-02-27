# -*- coding: utf-8 -*-
"""
Created on Wed Jan  7 16:44:24 2026

@author: Sebatón
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class PatentTextRepository(ABC):
    @abstractmethod
    def save_raw_text(self, patent_id: int, raw_text: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_raw_text(self, patent_id: int) -> str:
        raise NotImplementedError
