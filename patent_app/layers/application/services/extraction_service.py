# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Optional

from patent_app.layers.application.services.prompts import (
    PROMPT_VERSION,
    SYSTEM_PROMPT,
    USER_PROMPT_TEMPLATE,
    SCAN_TASK,
    SCAN_SYSTEM_PROMPT,
    SCAN_USER_PROMPT_TEMPLATE,
)
from patent_app.layers.application.services.text_slicer import (
    PatentTextSlicer,
    SliceConfig,
)
from patent_app.layers.domain.repositories.extraction_repository import (
    ExtractionRepository,
)
from patent_app.layers.domain.repositories.llm_cache_repository import (
    LlmCacheRepository,
)
from patent_app.layers.domain.repositories.patent_repository import PatentRepository
from patent_app.layers.domain.repositories.patent_text_repository import (
    PatentTextRepository,
)


class ExtractionService:
    """
    Application-layer orchestrator for "extract + persist".

    Responsibilities:
    - Load patent metadata + raw text from repositories
    - Slice raw text to a bounded prompt payload
    - Step 1/2: scan chunks for relevance (cheap) and cache results
    - Step 2/2: extract structured JSON only from relevant chunks and cache results
    - Robustly parse "JSON-only" output even if model adds trailing text / fences
    - Enforce invariants: prefer null over booleans for unknowns
    - Persist extraction + LLM cache (SQLite)
    """

    _TASK_EXTRACT_FULL = "extract_full_v1"

    def __init__(
        self,
        patent_repo: PatentRepository,
        patent_text_repo: PatentTextRepository,
        extraction_repo: ExtractionRepository,
        llm_cache_repo: LlmCacheRepository,
        llm: Any,
    ) -> None:
        self._patent_repo = patent_repo
        self._patent_text_repo = patent_text_repo
        self._extraction_repo = extraction_repo
        self._llm_cache_repo = llm_cache_repo
        self._llm = llm

        self._slicer = PatentTextSlicer()
        self._slice_cfg = SliceConfig(
            max_chars=6500,
            max_blocks=3,
            block_char_limit=1800,
            include_claims=False,
        )

    def extract_and_store(self, patent_id: int, provider: str) -> None:
        patent = self._patent_repo.get(patent_id)
        if not patent:
            raise ValueError(f"Patent not found: id={patent_id}")

        raw_text = self._patent_text_repo.get_raw_text(patent_id)

        slice_result = self._slicer.slice(raw_text, self._slice_cfg)
        packed_text = slice_result.packed_text

        model = self._llm_model_name()

        # Step 1/2: scan + filter relevant blocks to reduce tokens/latency.
        filtered_text = self._filter_relevant_text(
            patent_id=patent_id,
            packed_text=packed_text,
            provider=provider,
            model=model,
        )

        # Step 2/2: extract on filtered_text (cached by filtered hash).
        chunk_hash = self._hash_text(filtered_text)
        cached = self._llm_cache_repo.get(
            chunk_hash=chunk_hash,
            task=self._TASK_EXTRACT_FULL,
            provider=provider,
            model=model,
            prompt_version=PROMPT_VERSION,
        )

        if cached is not None:
            obj = self._ensure_dict(json.loads(cached.result_json))
        else:
            user_prompt = USER_PROMPT_TEMPLATE.format(patent_text=filtered_text)

            # Fast preflight (fail early instead of waiting timeout)
            if hasattr(self._llm, "check_ready"):
                self._llm.check_ready()

            content = self._llm.chat_completion(SYSTEM_PROMPT, user_prompt)
            obj = self._parse_json_object_with_retry(
                content=content,
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt,
            )
            obj = self._normalize_extraction_obj(obj)

            self._llm_cache_repo.upsert(
                patent_id=patent_id,
                chunk_hash=chunk_hash,
                task=self._TASK_EXTRACT_FULL,
                provider=provider,
                model=model,
                prompt_version=PROMPT_VERSION,
                result_json=json.dumps(obj, ensure_ascii=False),
            )

        # Persist extraction (source of truth for end-user results)
        self._extraction_repo.add(
            patent_id=patent_id,
            provider=provider,
            model=model,
            prompt_version=PROMPT_VERSION,
            extraction_json=json.dumps(obj, ensure_ascii=False),
        )

    def _filter_relevant_text(
        self,
        patent_id: int,
        packed_text: str,
        provider: str,
        model: str,
    ) -> str:
        """
        Scanner step: split packed_text into blocks, keep only those marked relevant.

        Cache key:
        (chunk_hash, task=SCAN_TASK, provider, model, prompt_version)
        """
        chunks = self._split_packed_text_blocks(packed_text)
        if not chunks:
            return packed_text

        kept: list[str] = []

        # Always keep ABSTRACT if present (anchors organism/product).
        for label, chunk_text in chunks:
            if label == "ABSTRACT":
                kept.append(chunk_text)

        for label, chunk_text in chunks:
            if label == "ABSTRACT":
                continue

            chash = self._hash_text(chunk_text)
            cached = self._llm_cache_repo.get(
                chunk_hash=chash,
                task=SCAN_TASK,
                provider=provider,
                model=model,
                prompt_version=PROMPT_VERSION,
            )

            if cached is not None:
                try:
                    scan_obj = json.loads(cached.result_json)
                except Exception:
                    scan_obj = None
            else:
                scan_prompt = SCAN_USER_PROMPT_TEMPLATE.format(chunk_text=chunk_text)

                if hasattr(self._llm, "check_ready"):
                    self._llm.check_ready()

                scan_content = self._llm.chat_completion(
                    SCAN_SYSTEM_PROMPT,
                    scan_prompt,
                )
                scan_obj = self._extract_and_load_json(scan_content)

                self._llm_cache_repo.upsert(
                    patent_id=patent_id,
                    chunk_hash=chash,
                    task=SCAN_TASK,
                    provider=provider,
                    model=model,
                    prompt_version=PROMPT_VERSION,
                    result_json=json.dumps(scan_obj, ensure_ascii=False),
                )

            if isinstance(scan_obj, dict) and scan_obj.get("relevant") is True:
                kept.append(chunk_text)

        filtered = "\n\n".join([k for k in kept if k]).strip()

        # Fallback: if scanner kept almost nothing, use original to avoid empty prompts.
        if len(filtered) < 200:
            return packed_text

        return filtered

    @staticmethod
    def _split_packed_text_blocks(packed_text: str) -> list[tuple[str, str]]:
        """
        Split the packed text from PatentTextSlicer into labeled chunks.

        Recognizes (best-effort):
        - "### ABSTRACT"
        - "--- BLOCK <n> | ... ---"
        """
        chunks: list[tuple[str, str]] = []
        text = (packed_text or "").strip()
        if not text:
            return chunks

        # ABSTRACT (optional)
        abs_match = re.search(r"^###\s+ABSTRACT\s*$", text, flags=re.MULTILINE)
        if abs_match:
            start = abs_match.start()
            next_block = re.search(
                r"^---\s+BLOCK\s+\d+\s+\|.*?---\s*$",
                text[abs_match.end():],
                flags=re.MULTILINE,
            )
            end = abs_match.end() + next_block.start() if next_block else len(text)
            chunks.append(("ABSTRACT", text[start:end].strip()))

        # BLOCKS
        block_headers = list(
            re.finditer(
                r"^---\s+BLOCK\s+(\d+)\s+\|.*?---\s*$",
                text,
                flags=re.MULTILINE,
            )
        )
        for i, hdr in enumerate(block_headers):
            start = hdr.start()
            end = block_headers[i + 1].start() if i + 1 < len(block_headers) else len(text)
            chunks.append((f"BLOCK_{hdr.group(1)}", text[start:end].strip()))

        return chunks

    def _llm_model_name(self) -> str:
        """
        Returns the model identifier that will be sent to the provider endpoint.
        For lm_studio_client, cfg.model must match /v1/models 'id'.
        """
        if hasattr(self._llm, "_cfg") and getattr(self._llm, "_cfg") is not None:
            return getattr(self._llm._cfg, "model", "unknown")  # type: ignore[attr-defined]
        return "unknown"

    def _parse_json_object_with_retry(
        self,
        content: str,
        system_prompt: str,
        user_prompt: str,
        max_attempts: int = 2,
    ) -> dict:
        last_err: Optional[Exception] = None
        text = (content or "").strip()

        for attempt in range(max_attempts):
            try:
                return self._extract_and_load_json(text)
            except Exception as e:
                last_err = e

            # Attempt failed:
            # Do a "JSON repair" pass WITHOUT re-sending patent_text (token-saver).
            repair_system = (
                "You are a strict JSON repair tool. "
                "Return ONLY a single valid JSON object. "
                "No markdown. No commentary. No extra text. "
                "The first character MUST be '{' and the last MUST be '}'."
            )
            repair_user = (
                "Fix the following into a single valid JSON object.\n"
                "- Do NOT add new information.\n"
                "- If a field is unknown / not supported by evidence, use null.\n"
                "- Keep keys as-is when possible.\n\n"
                "INPUT:\n"
                "```text\n"
                f"{text}\n"
                "```"
            )

            # Note: we intentionally do NOT include user_prompt again (token-cost control).
            text = self._llm.chat_completion(repair_system, repair_user).strip()

        raise ValueError(f"LLM did not return valid JSON after retry: {last_err}")

    @staticmethod
    def _ensure_dict(obj: object) -> dict:
        if not isinstance(obj, dict):
            raise ValueError("JSON root must be an object")
        return obj

    @classmethod
    def _extract_and_load_json(cls, text: str) -> dict:
        raw = (text or "").strip()

        # Strip common markdown fences if model violates contract.
        raw = cls._strip_markdown_fences(raw)

        # 1) Try strict JSON first
        try:
            return cls._ensure_dict(json.loads(raw))
        except json.JSONDecodeError:
            pass

        # 2) Extract first balanced JSON object (ignore trailing text)
        start = raw.find("{")
        if start == -1:
            raise ValueError("No '{' found in model output")

        depth = 0
        in_str = False
        escape = False

        for i in range(start, len(raw)):
            ch = raw[i]

            if in_str:
                if escape:
                    escape = False
                    continue
                if ch == "\\":
                    escape = True
                    continue
                if ch == '"':
                    in_str = False
                continue

            if ch == '"':
                in_str = True
                continue

            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = raw[start : i + 1].strip()

                    # 2a) Direct parse
                    try:
                        return cls._ensure_dict(json.loads(candidate))
                    except json.JSONDecodeError:
                        pass

                    # 2b) Candidate is a JSON string containing JSON (double parse)
                    if candidate.startswith('"') and candidate.endswith('"'):
                        inner = json.loads(candidate)
                        return cls._ensure_dict(json.loads(inner))

                    # 2c) Common escaped-object artifact: {\"a\": 1}
                    if '\\"' in candidate:
                        unescaped = candidate.replace('\\"', '"')
                        unescaped = unescaped.replace("\\n", "\n").replace("\\t", "\t")
                        unescaped = unescaped.replace("\\\\", "\\")
                        return cls._ensure_dict(json.loads(unescaped))

                    raise ValueError("Extracted JSON-like object but could not parse it")

        raise ValueError("Found '{' but could not extract a full JSON object")

    @staticmethod
    def _strip_markdown_fences(raw: str) -> str:
        """
        Remove surrounding ```json ... ``` or ``` ... ``` fences (best effort).
        """
        text = (raw or "").strip()
        if text.startswith("```"):
            # remove first fence line
            text = re.sub(r"^```[a-zA-Z0-9_-]*\s*\n", "", text)
            # remove ending fence
            text = re.sub(r"\n```$", "", text)
        return text.strip()

    @staticmethod
    def _normalize_extraction_obj(obj: dict) -> dict:
        """
        Invariant: prefer null over booleans for unknowns.

        - product.is_known: if bool -> null
        - induction_strategy.*.used: if bool -> null
        """
        if not isinstance(obj, dict):
            return obj

        product = obj.get("product")
        if isinstance(product, dict) and isinstance(product.get("is_known"), bool):
            product["is_known"] = None

        ind = obj.get("induction_strategy")
        if isinstance(ind, dict):
            for _, v in ind.items():
                if isinstance(v, dict) and isinstance(v.get("used"), bool):
                    v["used"] = None

        return obj

    @staticmethod
    def _hash_text(text: str) -> str:
        return hashlib.sha256((text or "").encode("utf-8")).hexdigest()
