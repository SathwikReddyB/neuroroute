"""Unit tests for Phase 0 config loading and model wrapper error/timing handling."""

from __future__ import annotations

from types import SimpleNamespace

import httpx

from app.core.config import estimate_cost_units, load_config
from app.models.ollama import OllamaChatModel, OllamaEmbeddingModel
from app.models.registry import build_registry


class _FakeOllamaClient:
    """Fake Ollama client for unit-testing response mapping and error handling."""

    def __init__(self, exc: Exception | None = None) -> None:
        self._exc = exc
        self.last_chat_kwargs: dict = {}

    def chat(self, **kwargs):
        self.last_chat_kwargs = kwargs
        if self._exc:
            raise self._exc
        return SimpleNamespace(
            load_duration=250_000_000,
            prompt_eval_count=12,
            eval_count=8,
            message=SimpleNamespace(content="  hello world  "),
        )

    def embed(self, **kwargs):
        if self._exc:
            raise self._exc
        return SimpleNamespace(
            load_duration=100_000_000,
            prompt_eval_count=5,
            embeddings=[[0.1, 0.2, 0.3]],
        )


def test_load_config_defaults_and_strong_disabled() -> None:
    cfg = load_config()
    assert cfg.models["small"].name == "qwen2.5:1.5b"
    assert cfg.models["medium"].name == "qwen2.5-coder:7b"
    assert cfg.models["verifier"].name == "llama3.2:3b"
    assert cfg.models["embeddings"].name == "nomic-embed-text"
    assert cfg.models["strong"].enabled is False
    assert cfg.ollama.seed == 42
    assert cfg.models["small"].temperature == 0.0
    assert cfg.models["medium"].temperature == 0.0
    assert "code" in cfg.escalation_orders
    assert set(cfg.budgets.keys()) == {"fast", "balanced", "careful"}

    registry = build_registry(cfg)
    assert not registry.has_chat("strong")
    assert set(registry.chat_models.keys()) == {"small", "medium", "verifier"}


def test_estimate_cost_units() -> None:
    cfg = load_config()
    assert estimate_cost_units("small", 100, cfg) == 100.0
    assert estimate_cost_units("medium", 100, cfg) == 400.0
    assert estimate_cost_units("verifier", 50, cfg) == 100.0


def test_ollama_chat_wrapper_logs_tokens_and_load_duration() -> None:
    cfg = load_config()
    fake = _FakeOllamaClient()
    model = OllamaChatModel("small", cfg.models["small"], cfg, client=fake)
    resp = model.generate("hi")
    assert fake.last_chat_kwargs["options"]["temperature"] == 0.0
    assert fake.last_chat_kwargs["options"]["seed"] == 42
    assert resp.success is True
    assert resp.timed_out is False
    assert resp.text == "hello world"
    assert resp.prompt_tokens == 12
    assert resp.completion_tokens == 8
    assert resp.total_tokens == 20
    assert resp.load_duration_ms == 250.0
    assert resp.cost_units_estimate == 20.0


def test_ollama_chat_wrapper_handles_timeout_and_errors() -> None:
    cfg = load_config()
    timeout_model = OllamaChatModel(
        "small",
        cfg.models["small"],
        cfg,
        client=_FakeOllamaClient(httpx.ReadTimeout("timed out")),
    )
    timeout_resp = timeout_model.generate("hi")
    assert timeout_resp.success is False
    assert timeout_resp.timed_out is True
    assert "Timeout" in (timeout_resp.error or "")

    err_model = OllamaChatModel(
        "small",
        cfg.models["small"],
        cfg,
        client=_FakeOllamaClient(RuntimeError("connection refused")),
    )
    err_resp = err_model.generate("hi")
    assert err_resp.success is False
    assert err_resp.timed_out is False
    assert "RuntimeError" in (err_resp.error or "")


def test_ollama_embedding_wrapper_logs_vectors_and_load_duration() -> None:
    cfg = load_config()
    emb = OllamaEmbeddingModel(
        "embeddings", cfg.models["embeddings"], cfg, client=_FakeOllamaClient()
    )
    resp = emb.embed(["test"])
    assert resp.success is True
    assert resp.embeddings == [[0.1, 0.2, 0.3]]
    assert resp.load_duration_ms == 100.0
    assert resp.prompt_tokens == 5
    assert resp.cost_units_estimate == 1.0
