# -*- coding: utf-8 -*-
"""LM Studio client (OpenAI-compatible).

Reglas:
- El "model" enviado a /v1/chat/completions debe ser el ID real de /v1/models
  (ej: "qwen2.5-7b-instruct_openthoughts3_300k_annotated_qwen3-32b").
- Si se configuró un nombre "humano" por error, intentamos resolverlo.
- Devolvemos SOLO el primer objeto JSON balanceado del output.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import List, Optional

import requests


class LlmClientError(Exception):
    pass


@dataclass(frozen=True)
class LmStudioConfig:
    base_url: str
    model: str
    timeout_s: int = 900  # 300 te queda justo con prompts largos


class LmStudioClient:
    def __init__(self, cfg: LmStudioConfig) -> None:
        self._cfg = cfg
        self._resolved_model_id: Optional[str] = None

    def check_ready(self) -> None:
        """Fail fast si el server no responde o el model no existe."""
        self._resolve_model_id()

    def list_models(self) -> List[str]:
        url = self._cfg.base_url.rstrip("/") + "/v1/models"
        try:
            resp = requests.get(url, timeout=min(self._cfg.timeout_s, 30))
        except requests.RequestException as e:
            raise LlmClientError(f"Connection error: {e}") from e

        if resp.status_code != 200:
            raise LlmClientError(f"HTTP {resp.status_code}: {resp.text[:400]}")

        payload = resp.json()
        data = payload.get("data") or []
        ids: List[str] = []
        for item in data:
            mid = item.get("id")
            if isinstance(mid, str) and mid.strip():
                ids.append(mid.strip())
        return ids

    def chat_completion(self, system_prompt: str, user_prompt: str) -> str:
        url = self._cfg.base_url.rstrip("/") + "/v1/chat/completions"
        model_id = self._resolve_model_id()

        payload = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.0,
            "max_tokens": 600,
        }

        try:
            resp = requests.post(url, json=payload, timeout=self._cfg.timeout_s)
        except requests.RequestException as e:
            raise LlmClientError(f"Connection error: {e}") from e

        if resp.status_code != 200:
            raise LlmClientError(f"HTTP {resp.status_code}: {resp.text[:400]}")

        try:
            data = resp.json()
        except ValueError as e:
            raise LlmClientError(
                "Server returned non-JSON response.\n"
                f"First 400 chars:\n{resp.text[:400]}"
            ) from e

        content = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )
        if not isinstance(content, str):
            raise LlmClientError("Invalid response shape: missing choices[0].message.content")

        content = content.strip()

        # Fast path: ya es JSON válido
        try:
            json.loads(content)
            return content
        except json.JSONDecodeError:
            pass

        # Fallback: extraer el primer objeto JSON balanceado
        candidate = self._extract_json_object(content)
        try:
            json.loads(candidate)
        except json.JSONDecodeError as e:
            raise LlmClientError(
                "Model returned JSON-like text but it is invalid JSON.\n"
                f"First 400 chars:\n{content[:400]}"
            ) from e

        return candidate

    def _resolve_model_id(self) -> str:
        if self._resolved_model_id:
            return self._resolved_model_id

        available = self.list_models()
        if not available:
            raise LlmClientError("LM Studio returned an empty model list from /v1/models")

        cfg_model = (self._cfg.model or "").strip()
        if cfg_model in available:
            self._resolved_model_id = cfg_model
            return cfg_model

        norm_cfg = self._normalize_model_token(cfg_model)
        for mid in available:
            if self._normalize_model_token(mid) == norm_cfg:
                self._resolved_model_id = mid
                return mid

        for mid in available:
            if norm_cfg and norm_cfg in self._normalize_model_token(mid):
                self._resolved_model_id = mid
                return mid

        raise LlmClientError(
            "Configured model is not a valid LM Studio model id.\n"
            f"Configured: {cfg_model!r}\n"
            f"Available ids: {available}"
        )

    @staticmethod
    def _normalize_model_token(text: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", (text or "").lower())

    @staticmethod
    def _extract_json_object(text: str) -> str:
        text = text.strip()

        # strip ```json fences si aparecen
        if text.startswith("```"):
            text = re.sub(r"^```[a-zA-Z0-9_-]*\n", "", text)
            text = re.sub(r"```\s*$", "", text).strip()

        start = text.find("{")
        if start < 0:
            raise LlmClientError("Model output did not contain '{'.")

        depth = 0
        in_str = False
        esc = False

        for i in range(start, len(text)):
            ch = text[i]

            if in_str:
                if esc:
                    esc = False
                    continue
                if ch == "\\":
                    esc = True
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
                    return text[start : i + 1].strip()

        raise LlmClientError("Model output contained '{' but no complete JSON object was found.")
