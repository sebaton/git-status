# -*- coding: utf-8 -*-
"""
Created on Mon Jan  5 14:50:47 2026

@author: Sebatón

Bulk ingest of Google Patents into the local SQLite DB used by patent_project.

This script:
- Fetches the Google Patents HTML page for each URL
- Extracts title + abstract + description + claims
- Stores metadata into patents
- Stores full text into patent_blob (gzip)
- Stores chunks into patent_chunks

Run:
    python tools/ingest_google_patents.py --urls <URL1> <URL2> ...
or:
    python tools/ingest_google_patents.py --file urls.txt
"""

from __future__ import annotations

import argparse
import re
import sys
import time
from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, Tuple

import requests
from bs4 import BeautifulSoup

from patent_app.dependencies import build_container
from patent_app.layers.application.use_cases.create_patent_with_text import (
    CreatePatentWithText,
)


@dataclass(frozen=True)
class IngestItem:
    title: str
    url: str
    tags: str
    notes: str
    raw_text: str


class GooglePatentsFetcher:
    def __init__(self, timeout_s: int = 60) -> None:
        self._timeout_s = timeout_s

    def fetch_html(self, url: str) -> str:
        headers = {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
        }
        r = requests.get(url, headers=headers, timeout=self._timeout_s)
        r.raise_for_status()
        return r.text


class GooglePatentsHtmlParser:
    """
    Extracts title/abstract/description/claims from a Google Patents HTML page.

    Strategy:
    - Prefer semantic "section[itemprop=...]" blocks when present.
    - Fallback to text heuristics if needed.
    """

    def parse(self, url: str, html: str) -> IngestItem:
        soup = BeautifulSoup(html, "html.parser")

        title = self._extract_title(soup) or self._fallback_title_from_h1(soup) or ""

        abstract = self._extract_section_text(soup, itemprop="abstract")
        description = self._extract_section_text(soup, itemprop="description")
        claims = self._extract_section_text(soup, itemprop="claims")

        raw_text = self._pack_raw_text(title=title, abstract=abstract, description=description, claims=claims)

        # minimal defaults; you can enrich later
        tags = ""
        notes = ""

        return IngestItem(
            title=title.strip(),
            url=url.strip(),
            tags=tags,
            notes=notes,
            raw_text=raw_text.strip(),
        )

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> str:
        meta = soup.find("meta", attrs={"name": "DC.title"})
        if meta and meta.get("content"):
            return str(meta["content"])
        meta2 = soup.find("meta", attrs={"property": "og:title"})
        if meta2 and meta2.get("content"):
            return str(meta2["content"])
        return ""

    @staticmethod
    def _fallback_title_from_h1(soup: BeautifulSoup) -> str:
        h1 = soup.find("h1")
        if not h1:
            return ""
        return h1.get_text(" ", strip=True)

    @staticmethod
    def _extract_section_text(soup: BeautifulSoup, itemprop: str) -> str:
        sec = soup.find("section", attrs={"itemprop": itemprop})
        if not sec:
            return ""
        return sec.get_text("\n", strip=True)

    @staticmethod
    def _pack_raw_text(title: str, abstract: str, description: str, claims: str) -> str:
        parts = []
        if title:
            parts.append("TITLE:\n" + title.strip())
        if abstract:
            parts.append("ABSTRACT:\n" + abstract.strip())
        if description:
            parts.append("DESCRIPTION:\n" + description.strip())
        if claims:
            parts.append("CLAIMS:\n" + claims.strip())
        return "\n\n".join(parts)


def _normalize_google_patents_url(url: str) -> str:
    u = (url or "").strip()
    if not u:
        return ""
    u = u.split("#", 1)[0]
    u = u.split("?", 1)[0]
    if u.endswith("/"):
        u = u[:-1]
    return u


def _read_urls_from_file(path: str) -> Sequence[str]:
    urls: list[str] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            urls.append(_normalize_google_patents_url(line))
    return urls


def _ingest_one(url: str) -> Tuple[bool, str]:
    container = build_container()

    fetcher = GooglePatentsFetcher()
    parser = GooglePatentsHtmlParser()

    clean_url = _normalize_google_patents_url(url)
    html = fetcher.fetch_html(clean_url)
    item = parser.parse(url=clean_url, html=html)

    if not item.title:
        return False, f"FAIL url={url} error=ValueError: empty title after parsing"
    if not item.raw_text:
        return False, f"FAIL url={url} error=ValueError: empty raw_text after parsing"

    create_with_text_uc = CreatePatentWithText(
        patent_repo=container.patent_repo,
        patent_text_repo=container.patent_text_repo,
        patent_chunk_repo=container.patent_chunk_repo,
    )

    try:
        new_id = create_with_text_uc.execute(
            title=item.title,
            url=item.url,
            tags=item.tags,
            notes=item.notes,
            raw_text=item.raw_text,
        )
        return True, f"OK id={new_id} title={item.title}"
    except Exception as e:  # keep script resilient; do not break app
        msg = str(e)
        if "UNIQUE constraint failed: patents.url" in msg:
            return False, f"SKIP duplicate url={item.url}"
        return False, f"FAIL url={url} error={type(e).__name__}: {e}"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Bulk ingest Google Patents into patent_project DB.")
    ap.add_argument("--file", type=str, default="", help="Text file with one URL per line.")
    ap.add_argument("--urls", nargs="*", default=[], help="One or more Google Patents URLs.")
    ap.add_argument("--sleep", type=float, default=1.0, help="Seconds to sleep between requests.")
    args = ap.parse_args(argv)

    urls: list[str] = []
    if args.file:
        urls.extend(_read_urls_from_file(args.file))
    urls.extend(_normalize_google_patents_url(u) for u in args.urls)

    urls = [u for u in urls if u]

    if not urls:
        ap.print_help()
        return 2

    ok = 0
    fail = 0

    for i, url in enumerate(urls, 1):
        success, msg = _ingest_one(url)
        print(f"[{i}/{len(urls)}] {msg}")
        if success:
            ok += 1
        else:
            fail += 1
        time.sleep(max(0.0, float(args.sleep)))

    print(f"\nDONE ok={ok} fail={fail}")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
