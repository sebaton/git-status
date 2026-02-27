# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:55:17 2026

@author: Sebastian
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class SliceConfig:
    max_chars: int = 28000
    max_blocks: int = 6
    block_char_limit: int = 2500
    include_claims: bool = False


@dataclass(frozen=True)
class SliceResult:
    packed_text: str
    sections_used: List[str]
    selected_block_scores: List[Tuple[int, float]]  # (block_index, score)


class PatentTextSlicer:
    """
    Heuristic slicer for patent text (Lens or pasted text).
    Produces a compact "extract pack" biased toward fermentation/media/process keywords.
    """

    _ABSTRACT_PATTERNS: Sequence[re.Pattern] = (
        re.compile(r"^\s*abstract\s*[:\-]?\s*$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^\s*summary\s*[:\-]?\s*$", re.IGNORECASE | re.MULTILINE),
    )

    _CLAIMS_PATTERNS: Sequence[re.Pattern] = (
        re.compile(r"^\s*claims\s*[:\-]?\s*$", re.IGNORECASE | re.MULTILINE),
    )

    _DESCRIPTION_PATTERNS: Sequence[re.Pattern] = (
        re.compile(r"^\s*description\s*[:\-]?\s*$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^\s*detailed\s+description\s*[:\-]?\s*$", re.IGNORECASE | re.MULTILINE),
        re.compile(r"^\s*background\s*[:\-]?\s*$", re.IGNORECASE | re.MULTILINE),
    )

    def __init__(self, keywords: Optional[Sequence[str]] = None) -> None:
        self._keywords = [k.lower() for k in (keywords or self._default_keywords())]

    def slice(self, raw_text: str, cfg: SliceConfig) -> SliceResult:
        text = (raw_text or "").strip()
        if not text:
            return SliceResult(packed_text="", sections_used=[], selected_block_scores=[])

        abstract = self._extract_section(text, self._ABSTRACT_PATTERNS)
        claims = self._extract_section(text, self._CLAIMS_PATTERNS) if cfg.include_claims else ""
        description = self._extract_section(text, self._DESCRIPTION_PATTERNS)

        blocks = self._split_into_blocks(description or text)
        scored = self._score_blocks(blocks)

        top = scored[: cfg.max_blocks]
        packed = self._build_pack(abstract=abstract, blocks=blocks, top=top, claims=claims, cfg=cfg)

        sections = []
        if abstract:
            sections.append("abstract")
        if top:
            sections.append("description_blocks")
        if claims:
            sections.append("claims")

        return SliceResult(
            packed_text=packed,
            sections_used=sections,
            selected_block_scores=[(i, s) for (i, s, _b) in top],
        )

    @staticmethod
    def _default_keywords() -> List[str]:
        # Focused on fermentation + media + secondary metabolism induction.
        return [
            "fermentation",
            "culture",
            "cultivation",
            "medium",
            "media",
            "broth",
            "carbon source",
            "nitrogen source",
            "c/n",
            "cn ratio",
            "fed-batch",
            "batch",
            "bioreactor",
            "shake flask",
            "submerged",
            "solid-state",
            "secondary metabolite",
            "metabolite",
            "antibacterial",
            "antimicrobial",
            "plant growth",
            "pgp",
            "induce",
            "induction",
            "stress",
            "limitation",
            "nitrogen limitation",
            "carbon limitation",
            "ph",
            "temperature",
            "dissolved oxygen",
            "aeration",
            "agitation",
            "time course",
            "production",
            "yield",
        ]

    def _extract_section(self, text: str, header_patterns: Sequence[re.Pattern]) -> str:
        """
        Extract a section starting at the first detected header until the next major header.
        If not found, returns "".
        """
        starts = []
        for pat in header_patterns:
            m = pat.search(text)
            if m:
                starts.append(m.start())

        if not starts:
            return ""

        start = min(starts)
        # End at next ALLCAPS-ish header or at the next known header (abstract/claims/description/background).
        end = self._next_header_pos(text, start + 1)
        return text[start:end].strip()

    def _next_header_pos(self, text: str, from_pos: int) -> int:
        candidates = []

        # A) Known headers
        for pats in (self._ABSTRACT_PATTERNS, self._DESCRIPTION_PATTERNS, self._CLAIMS_PATTERNS):
            for pat in pats:
                m = pat.search(text, pos=from_pos)
                if m:
                    candidates.append(m.start())

        # B) Generic "big header" heuristic: line in caps or "1. Field of the invention"
        generic = re.compile(
            r"(?m)^\s*(?:[A-Z][A-Z \-/]{6,}|[0-9]+\.\s+[A-Za-z].{3,})\s*$"
        )
        m2 = generic.search(text, pos=from_pos)
        if m2:
            candidates.append(m2.start())

        return min(candidates) if candidates else len(text)

    def _split_into_blocks(self, text: str) -> List[str]:
        """
        Split by blank lines; fallback to chunking if needed.
        """
        t = (text or "").strip()
        if not t:
            return []

        parts = [p.strip() for p in re.split(r"\n\s*\n+", t) if p.strip()]
        if len(parts) >= 4:
            return parts

        # Fallback: chunk by fixed size if text has few blank lines
        chunk = 1500
        return [t[i : i + chunk].strip() for i in range(0, len(t), chunk) if t[i : i + chunk].strip()]

    def _score_blocks(self, blocks: Sequence[str]) -> List[Tuple[int, float, str]]:
        scored: List[Tuple[int, float, str]] = []
        for i, b in enumerate(blocks):
            score = self._keyword_score(b)
            scored.append((i, score, b))

        # Sort: higher score first; tie-breaker shorter first (more "dense")
        scored.sort(key=lambda x: (x[1], -len(x[2])), reverse=True)
        return scored

    def _keyword_score(self, block: str) -> float:
        b = (block or "").lower()
        if not b:
            return 0.0

        score = 0.0
        for kw in self._keywords:
            if kw in b:
                # small bump per keyword presence
                score += 1.0

        # Bonus if looks like conditions/table-ish (common in methods)
        if re.search(r"\b(pH|rpm|°c|celsius|g/l|mg/l|vvm|do|dissolved oxygen)\b", b, re.IGNORECASE):
            score += 2.0

        # Bonus if mentions time / hours / days
        if re.search(r"\b(\d+)\s*(h|hr|hrs|hour|hours|day|days)\b", b, re.IGNORECASE):
            score += 1.0

        return score

    def _build_pack(
        self,
        abstract: str,
        blocks: Sequence[str],
        top: Sequence[Tuple[int, float, str]],
        claims: str,
        cfg: SliceConfig,
    ) -> str:
        parts: List[str] = []

        if abstract:
            parts.append("### ABSTRACT\n" + self._clamp(abstract, cfg.block_char_limit))

        if top:
            parts.append("### DESCRIPTION (SELECTED BLOCKS)")
            for idx, score, _b in top:
                b = blocks[idx]
                parts.append(f"\n--- BLOCK {idx} | score={score:.1f} ---\n{self._clamp(b, cfg.block_char_limit)}")

        if claims:
            parts.append("### CLAIMS\n" + self._clamp(claims, cfg.block_char_limit))

        packed = "\n\n".join(parts).strip()
        return self._clamp(packed, cfg.max_chars)

    @staticmethod
    def _clamp(text: str, max_chars: int) -> str:
        t = (text or "").strip()
        if len(t) <= max_chars:
            return t
        return t[:max_chars].rstrip()
