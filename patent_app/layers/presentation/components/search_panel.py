# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:14:58 2026

@author: Sebastian
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import streamlit as st


@dataclass(frozen=True)
class SearchParams:
    query: str
    tag_filter: str
    extracted: Optional[bool]


def render_search_panel() -> SearchParams:
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        q = st.text_input("Search (title/tags/notes)")
    with col2:
        tag = st.text_input("Tag filter")
    with col3:
        mode = st.selectbox("Extraction", ["All", "Only extracted", "Only not extracted"], index=0)

    extracted = None
    if mode == "Only extracted":
        extracted = True
    elif mode == "Only not extracted":
        extracted = False

    return SearchParams(query=q, tag_filter=tag, extracted=extracted)
