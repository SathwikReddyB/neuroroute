"""Ollama chat and embedding model wrappers with latency & load_duration tracking."""

from __future__ import annotations

import time
from typing import Sequence

import httpx
import ollama

from app.core.config import AppConfig, ModelConfig, estimate_cost_units
from app.models.base import (
    BaseChatModel,
    BaseEmbeddingModel,
    EmbeddingResponse,
    ModelResponse,
)


def _ns_to_ms(value: int | None) -> float:
    """Convert Ollama nanosecond durations to rounded milliseconds."""
    if not value or value <= 0:
        return 0.0
    return round(value / 1_000_000.0, 2)


class OllamaChatModel(BaseChatModel):
    """Synchronous wrapper around ollama.Client.chat."""

    def __init__(
        self,
        model_key: str,
        model_cfg: ModelConfig,
        app_cfg: AppConfig,
        client: ollama.Client | None = None,
    ) -> None:
        if not model_cfg.name:
            raise ValueError(f"Ollama model '{model_key}' requires a non-empty name.")
        self.model_key = model_key
        self.model_name = model_cfg.name
        self._model_cfg = model_cfg
        self._app_cfg = app_cfg
        self._client = client or ollama.Client(
            host=app_cfg.ollama.base_url,
            timeout=model_cfg.timeout_s,
        )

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

        resolved_seed = (
            seed
            if seed is not None
            else (
                self._model_cfg.seed
                if self._model_cfg.seed is not None
                else self._app_cfg.ollama.seed
            )
        )
        options: dict[str, float | int] = {
            "temperature": (
                temperature if temperature is not None else self._model_cfg.temperature
            ),
            "seed": resolved_seed,
        }
        if max_tokens is not None:
            options["num_predict"] = max_tokens

        started = time.perf_counter()
        try:
            resp = self._client.chat(
                model=self.model_name,
                messages=messages,
                options=options,
                keep_alive=self._app_cfg.ollama.keep_alive,
            )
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
        load_ms = _ns_to_ms(resp.load_duration)
        inference_ms = round(max(0.0, elapsed_ms - load_ms), 2)
        prompt_tokens = int(resp.prompt_eval_count or 0)
        completion_tokens = int(resp.eval_count or 0)
        total_tokens = prompt_tokens + completion_tokens

        return ModelResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            text=(resp.message.content or "").strip(),
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=elapsed_ms,
            load_duration_ms=load_ms,
            inference_latency_ms=inference_ms,
            cost_units_estimate=estimate_cost_units(
                self.model_key, total_tokens, self._app_cfg
            ),
            success=True,
        )


class OllamaEmbeddingModel(BaseEmbeddingModel):
    """Synchronous wrapper around ollama.Client.embed."""

    def __init__(
        self,
        model_key: str,
        model_cfg: ModelConfig,
        app_cfg: AppConfig,
        client: ollama.Client | None = None,
    ) -> None:
        if not model_cfg.name:
            raise ValueError(f"Ollama embedding '{model_key}' requires a non-empty name.")
        self.model_key = model_key
        self.model_name = model_cfg.name
        self._model_cfg = model_cfg
        self._app_cfg = app_cfg
        self._client = client or ollama.Client(
            host=app_cfg.ollama.base_url,
            timeout=model_cfg.timeout_s,
        )

    def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        text_list = list(texts)
        if not text_list:
            return EmbeddingResponse(model_key=self.model_key, model_name=self.model_name)

        started = time.perf_counter()
        try:
            resp = self._client.embed(
                model=self.model_name,
                input=text_list,
                keep_alive=self._app_cfg.ollama.keep_alive,
            )
        except httpx.TimeoutException as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return EmbeddingResponse(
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
            return EmbeddingResponse(
                model_key=self.model_key,
                model_name=self.model_name,
                latency_ms=elapsed_ms,
                inference_latency_ms=elapsed_ms,
                success=False,
                timed_out=False,
                error=f"{type(exc).__name__}: {exc}",
            )

        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        load_ms = _ns_to_ms(resp.load_duration)
        inference_ms = round(max(0.0, elapsed_ms - load_ms), 2)
        prompt_tokens = int(resp.prompt_eval_count or 0)
        vectors = [list(vec) for vec in (resp.embeddings or [])]

        return EmbeddingResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            embeddings=vectors,
            prompt_tokens=prompt_tokens,
            latency_ms=elapsed_ms,
            load_duration_ms=load_ms,
            inference_latency_ms=inference_ms,
            cost_units_estimate=estimate_cost_units(
                self.model_key, prompt_tokens, self._app_cfg
            ),
            success=True,
        )
