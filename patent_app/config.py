# -*- coding: utf-8 -*-
"""
App configuration.

Keep it minimal and explicit: no hidden globals, no side effects.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AppConfig:
    db_path: Path

    # LM Studio (OpenAI-compatible) endpoint
    lm_studio_base_url: str
    lm_studio_model: str

    # Timeouts in seconds (requests supports (connect, read))
    llm_connect_timeout_s: int = 5
    llm_read_timeout_s: int = 300


def default_config() -> AppConfig:
    # NOTE: model name should match EXACTLY what LM Studio exposes.
    return AppConfig(
        db_path=Path("data/patents.sqlite"),
        lm_studio_base_url="http://localhost:1234",
        lm_studio_model="qwen2.5-7b-instruct_openthoughts3_300k_annotated_qwen3-32b",
        llm_connect_timeout_s=5,
        llm_read_timeout_s=300,
    )
