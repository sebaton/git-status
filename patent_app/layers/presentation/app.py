# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:16:29 2026

@author: Sebastian
"""

from __future__ import annotations

import streamlit as st

from patent_app.dependencies import Container
from patent_app.layers.application.use_cases.compare_patents import ComparePatents
from patent_app.layers.application.use_cases.create_patent import CreatePatent
from patent_app.layers.application.use_cases.create_patent_with_text import CreatePatentWithText
from patent_app.layers.application.use_cases.extract_patent import ExtractPatent
from patent_app.layers.application.use_cases.list_patents import ListPatents
from patent_app.layers.domain.entities.patent import PatentCreate
from patent_app.layers.presentation.components.compare_panel import render_compare_selector
from patent_app.layers.presentation.components.patent_detail_panel import render_patent_detail
from patent_app.layers.presentation.components.results_panel import render_results_panel
from patent_app.layers.presentation.components.search_panel import render_search_panel


def run_app(container: Container) -> None:
    st.set_page_config(page_title="Patent App", layout="wide")
    st.title("Patent App — MVP")

    with st.sidebar:
        st.header("LM Studio")
        st.caption("Set these in config.py for now (we’ll make UI override later).")
        provider = "lm_studio"
        page = st.radio("Page", ["Library", "Ingest", "Compare"], index=0)

    create_uc = CreatePatent(container.patent_repo)
    create_with_text_uc = CreatePatentWithText(
        patent_repo=container.patent_repo,
        patent_text_repo=container.patent_text_repo,
        patent_chunk_repo=container.patent_chunk_repo,
    )
    list_uc = ListPatents(container.patent_repo)
    extract_uc = ExtractPatent(container.extraction_service)
    compare_uc = ComparePatents(container.patent_repo, container.extraction_repo)

    if page == "Ingest":
        render_ingest(create_uc, create_with_text_uc)
        return

    if page == "Compare":
        render_compare(container, compare_uc)
        return

    render_library(container, list_uc, extract_uc, provider)


def render_ingest(create_uc: CreatePatent, create_with_text_uc: CreatePatentWithText) -> None:
    st.subheader("Ingest (manual)")
    title = st.text_input("Title *")
    url = st.text_input("URL")
    tags = st.text_input("Tags (comma-separated)")
    notes = st.text_area("Notes", height=120)
    raw_text = st.text_area("Raw text (paste patent text)", height=240)

    col1, col2 = st.columns(2)

    with col1:
        if st.button("Save metadata only", type="secondary"):
            pid = create_uc.execute(PatentCreate(title=title, url=url, tags=tags, notes=notes))
            st.success(f"Saved metadata only. Patent ID={pid}")

    with col2:
        if st.button("Save + store text", type="primary"):
            pid = create_with_text_uc.execute(
                title=title,
                url=url,
                tags=tags,
                notes=notes,
                raw_text=raw_text,
            )
            st.success(f"Saved with text. Patent ID={pid}")


def render_library(
    container: Container,
    list_uc: ListPatents,
    extract_uc: ExtractPatent,
    provider: str,
) -> None:
    st.subheader("Library")
    params = render_search_panel()
    items = list_uc.execute(query=params.query, tag_filter=params.tag_filter, extracted=params.extracted)
    pid = render_results_panel(items)
    if pid is None:
        return

    patent = container.patent_repo.get(pid)
    if not patent:
        st.error("Patent not found.")
        return

    col1, col2 = st.columns([2, 1])

    with col1:
        render_patent_detail(patent, container.extraction_repo, container.patent_text_repo)

    with col2:
        st.markdown("### Actions")
        if st.button("Extract with LLM", type="primary"):
            extract_uc.execute(patent_id=pid, provider=provider)
            st.success("Extraction saved.")


def render_compare(container: Container, compare_uc: ComparePatents) -> None:
    st.subheader("Compare")
    items = container.patent_repo.list()
    all_ids = [p.id for (p, _n) in items]

    selected = render_compare_selector(all_ids)
    if len(selected) < 2:
        st.info("Pick at least 2.")
        return

    rows = compare_uc.execute(selected)
    st.dataframe(rows, use_container_width=True)
