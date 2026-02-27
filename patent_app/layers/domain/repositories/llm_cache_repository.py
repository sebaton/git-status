# -*- coding: utf-8 -*-
"""
Llm cache repository interface.

Cache key MUST include:
- chunk_hash (sha256 of exact text input)
- task (stable string)
- provider/model/prompt_version (so caches don't cross-contaminate)
"""

from __future__ import annotations

from typing import Optional, Protocol


class LlmCacheRepository(Protocol):
    def get(
        self,
        chunk_hash: str,
        task: str,
        provider: str,
        model: str,
        prompt_version: str,
    ) -> Optional[str]:
        """Return cached result_json (string) or None."""

    def upsert(
        self,
        patent_id: int,
        chunk_hash: str,
        task: str,
        provider: str,
        model: str,
        prompt_version: str,
        result_json: str,
    ) -> None:
        """Insert or replace cached JSON payload."""
