# -*- coding: utf-8 -*-
"""
Created on Wed Jan  7 16:46:29 2026

@author: Usuario
"""

from __future__ import annotations

from typing import List, Tuple


def chunk_text(
    raw_text: str,
    chunk_size_chars: int = 3000,
    overlap_chars: int = 250,
    section: str = "unknown",
) -> List[Tuple[int, str, str]]:
    """
    Chunk text by characters with overlap.

    Returns: List[(chunk_idx, section, chunk_text)]
    """
    if chunk_size_chars <= 0:
        raise ValueError("chunk_size_chars must be > 0")
    if overlap_chars < 0:
        raise ValueError("overlap_chars must be >= 0")
    if overlap_chars >= chunk_size_chars:
        raise ValueError("overlap_chars must be < chunk_size_chars")

    text = (raw_text or "").strip()
    if not text:
        return []

    chunks: List[Tuple[int, str, str]] = []
    start = 0
    idx = 0

    while start < len(text):
        end = min(start + chunk_size_chars, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append((idx, section, chunk))
            idx += 1
        if end >= len(text):
            break
        start = end - overlap_chars

    return chunks
