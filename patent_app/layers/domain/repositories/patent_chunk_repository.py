# -*- coding: utf-8 -*-
"""
Created on Wed Jan  7 16:44:58 2026

@author: Usuario
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import List, Tuple


class PatentChunkRepository(ABC):
    @abstractmethod
    def replace_chunks(
        self,
        patent_id: int,
        chunks: List[Tuple[int, str, str]],
    ) -> None:
        """
        Replace all chunks for a patent.

        chunks: List[(chunk_idx, section, chunk_text)]
        """
        raise NotImplementedError
