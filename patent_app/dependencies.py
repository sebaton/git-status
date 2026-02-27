# -*- coding: utf-8 -*-
"""
Dependency wiring (manual DI container).

Rules:
- Build infrastructure implementations here
- Inject into application services / use cases
- Keep presentation free of infra details
"""

from __future__ import annotations

from dataclasses import dataclass

from patent_app.config import AppConfig, default_config
from patent_app.layers.application.services.extraction_service import ExtractionService
from patent_app.layers.infrastructure.database.migrations import run_migrations
from patent_app.layers.infrastructure.database.sqlite_connection import SqliteConnectionFactory
from patent_app.layers.infrastructure.database.sqlite_extraction_repository import SqliteExtractionRepository
from patent_app.layers.infrastructure.database.sqlite_llm_cache_repository import SqliteLlmCacheRepository
from patent_app.layers.infrastructure.database.sqlite_patent_chunk_repository import SqlitePatentChunkRepository
from patent_app.layers.infrastructure.database.sqlite_patent_repository import SqlitePatentRepository
from patent_app.layers.infrastructure.database.sqlite_patent_text_repository import SqlitePatentTextRepository
from patent_app.layers.infrastructure.llm.lm_studio_client import LmStudioClient, LmStudioConfig


@dataclass(frozen=True)
class Container:
    config: AppConfig
    patent_repo: SqlitePatentRepository
    patent_text_repo: SqlitePatentTextRepository
    patent_chunk_repo: SqlitePatentChunkRepository
    extraction_repo: SqliteExtractionRepository
    llm_cache_repo: SqliteLlmCacheRepository
    llm_client: LmStudioClient
    extraction_service: ExtractionService


def build_container() -> Container:
    cfg = default_config()

    cx = SqliteConnectionFactory(cfg.db_path)
    run_migrations(cx)

    patent_repo = SqlitePatentRepository(cx)
    patent_text_repo = SqlitePatentTextRepository(cx)
    patent_chunk_repo = SqlitePatentChunkRepository(cx)
    extraction_repo = SqliteExtractionRepository(cx)
    llm_cache_repo = SqliteLlmCacheRepository(cx)

    llm_client = LmStudioClient(
        LmStudioConfig(
            base_url=cfg.lm_studio_base_url,
            model=cfg.lm_studio_model,
            connect_timeout_s=cfg.llm_connect_timeout_s,
            read_timeout_s=cfg.llm_read_timeout_s,
        )
    )

    extraction_service = ExtractionService(
        patent_repo=patent_repo,
        patent_text_repo=patent_text_repo,
        extraction_repo=extraction_repo,
        llm_cache_repo=llm_cache_repo,
        llm=llm_client,
    )

    return Container(
        config=cfg,
        patent_repo=patent_repo,
        patent_text_repo=patent_text_repo,
        patent_chunk_repo=patent_chunk_repo,
        extraction_repo=extraction_repo,
        llm_cache_repo=llm_cache_repo,
        llm_client=llm_client,
        extraction_service=extraction_service,
    )
