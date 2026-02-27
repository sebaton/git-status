# -*- coding: utf-8 -*-
"""
Created on Sun Jan  4 19:07:00 2026

@author: Sebastian
"""

from __future__ import annotations

from patent_app.dependencies import build_container
from patent_app.layers.presentation.app import run_app


def main() -> None:
    container = build_container()
    run_app(container)


if __name__ == "__main__":
    main()
