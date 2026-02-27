# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:15:25 2026

@author: Sebastian
"""

from __future__ import annotations

from typing import List, Tuple

import streamlit as st

from patent_app.layers.domain.entities.patent import Patent


def render_results_panel(items: List[Tuple[Patent, int]]) -> int | None:
    st.caption(f"{len(items)} patents")
    if not items:
        st.info("No results.")
        return None

    ids = [p.id for (p, _n) in items]
    return int(st.selectbox("Open patent", ids))
