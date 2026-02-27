# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:16:04 2026

@author: Sebastian
"""

from __future__ import annotations

from typing import List

import streamlit as st


def render_compare_selector(all_ids: List[int]) -> List[int]:
    return [int(x) for x in st.multiselect("Select 2–5 patents", all_ids, default=all_ids[:2])]
