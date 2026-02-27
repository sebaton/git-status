# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:15:45 2026

@author: Sebastian
"""

from __future__ import annotations

import json

import streamlit as st

from patent_app.layers.domain.entities.patent import Patent
from patent_app.layers.domain.repositories.extraction_repository import ExtractionRepository
from patent_app.layers.domain.repositories.patent_text_repository import PatentTextRepository


def render_patent_detail(
    patent: Patent,
    extraction_repo: ExtractionRepository,
    patent_text_repo: PatentTextRepository,
) -> None:
    st.subheader("Patent")

    st.write(f"**ID:** {patent.id}")
    st.write(f"**Title:** {patent.title}")
    st.write(f"**URL:** {patent.url}")
    st.write(f"**Tags:** {patent.tags}")
    st.write("**Notes:**")
    st.write(patent.notes)

    st.markdown("#### Raw text (from blob)")
    try:
        text = patent_text_repo.get_raw_text(patent.id)
    except Exception as e:
        st.warning(f"Raw text not available: {e}")
        text = ""

    st.text_area("Raw text (read-only)", value=text, height=220)

    st.markdown("#### Latest extraction")
    latest = extraction_repo.latest_for_patent(patent.id)
    if not latest:
        st.info("No extraction yet.")
        return

    obj = json.loads(latest.extraction_json)
    st.json(obj)
