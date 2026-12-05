"""Optional OpenAI-compatible strong model wrapper (activated when configured)."""

from __future__ import annotations

import time

import httpx

from app.core.config import AppConfig, ModelConfig, estimate_cost_units
from app.models.base import BaseChatModel, ModelResponse


class OpenAICompatChatModel(BaseChatModel):
    """Minimal HTTP wrapper for an OpenAI-compatible /chat/completions endpoint."""

    def __init__(
        self,
        model_key: str,
        model_cfg: ModelConfig,
        app_cfg: AppConfig,
    ) -> None:
        if not model_cfg.name or not model_cfg.base_url or not app_cfg.strong_api_key:
            raise ValueError(
                "Strong OpenAI-compatible model requires name, base_url, and STRONG_MODEL_API_KEY."
            )
        self.model_key = model_key
        self.model_name = model_cfg.name
        self._model_cfg = model_cfg
        self._app_cfg = app_cfg
        self._endpoint = f"{model_cfg.base_url.rstrip('/')}/chat/completions"

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float | None = None,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> ModelResponse:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        resolved_seed = seed if seed is not None else self._model_cfg.seed
        payload: dict[str, object] = {
            "model": self.model_name,
            "messages": messages,
            "temperature": (
                temperature if temperature is not None else self._model_cfg.temperature
            ),
        }
        if resolved_seed is not None:
            payload["seed"] = resolved_seed
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens

        headers = {
            "Authorization": f"Bearer {self._app_cfg.strong_api_key}",
            "Content-Type": "application/json",
        }
        started = time.perf_counter()
        try:
            with httpx.Client(timeout=self._model_cfg.timeout_s) as client:
                resp = client.post(self._endpoint, json=payload, headers=headers)
                resp.raise_for_status()
                data = resp.json()
        except httpx.TimeoutException as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return ModelResponse(
                model_key=self.model_key,
                model_name=self.model_name,
                latency_ms=elapsed_ms,
                inference_latency_ms=elapsed_ms,
                success=False,
                timed_out=True,
                error=f"Timeout after {self._model_cfg.timeout_s}s: {exc}",
            )
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return ModelResponse(
                model_key=self.model_key,
                model_name=self.model_name,
                latency_ms=elapsed_ms,
                inference_latency_ms=elapsed_ms,
                success=False,
                timed_out=False,
                error=f"{type(exc).__name__}: {exc}",
            )

        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        usage = data.get("usage") or {}
        prompt_tokens = int(usage.get("prompt_tokens") or 0)
        completion_tokens = int(usage.get("completion_tokens") or 0)
        total_tokens = int(usage.get("total_tokens") or (prompt_tokens + completion_tokens))
        choices = data.get("choices") or []
        text = ""
        if choices:
            text = ((choices[0].get("message") or {}).get("content") or "").strip()

        return ModelResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            text=text,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=elapsed_ms,
            load_duration_ms=0.0,
            inference_latency_ms=elapsed_ms,
            cost_units_estimate=estimate_cost_units(
                self.model_key, total_tokens, self._app_cfg
            ),
            success=True,
        )
