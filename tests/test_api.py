"""Phase 6 tests for FastAPI endpoints, trace persistence, benchmark loading, and Ollama errors."""

from __future__ import annotations

import hashlib
import py_compile
from pathlib import Path
from typing import Sequence

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.core.config import load_config
from app.core.models import StopReason
from app.core.traces import TraceStore
from app.models.base import (
    BaseChatModel,
    BaseEmbeddingModel,
    EmbeddingResponse,
    ModelResponse,
)
from app.models.registry import ModelRegistry
from app.tools.retrieval import HybridRetriever


class _FakeEmbed(BaseEmbeddingModel):
    model_key = "embeddings"
    model_name = "fake-embed"

    def __init__(self, fail: bool = False) -> None:
        self._fail = fail

    def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        if self._fail:
            return EmbeddingResponse(
                model_key=self.model_key,
                model_name=self.model_name,
                success=False,
                error="ConnectError: Ollama down",
            )
        vectors = []
        for text in texts:
            vec = [0.0] * 64
            for tok in text.lower().split():
                idx = int(hashlib.md5(tok.encode()).hexdigest(), 16) % 64
                vec[idx] += 1.0
            vectors.append(vec)
        return EmbeddingResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            embeddings=vectors,
            latency_ms=4.0,
            cost_units_estimate=0.5,
            success=True,
        )


class _FakeChat(BaseChatModel):
    def __init__(self, key: str, *, text: str = "FINAL: Potassium (K)", fail_msg: str | None = None, timed_out: bool = False) -> None:
        self.model_key = key
        self.model_name = f"fake-{key}"
        self._text = text
        self._fail_msg = fail_msg
        self._timed_out = timed_out

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float | None = None,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> ModelResponse:
        if self._fail_msg:
            return ModelResponse(
                model_key=self.model_key,
                model_name=self.model_name,
                latency_ms=25.0,
                inference_latency_ms=25.0,
                success=False,
                timed_out=self._timed_out,
                error=self._fail_msg,
            )
        return ModelResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            text=self._text,
            total_tokens=20,
            latency_ms=15.0,
            inference_latency_ms=15.0,
            cost_units_estimate=20.0,
            success=True,
        )


def test_api_query_traces_and_saved_benchmark(tmp_path: Path) -> None:
    cfg = load_config()
    cfg.ollama.base_url = "http://127.0.0.1:19999"
    reg = ModelRegistry(
        config=cfg,
        chat_models={"small": _FakeChat("small", text="FINAL: K")},
        embeddings=_FakeEmbed(),
    )
    ret = HybridRetriever(reg.embeddings)
    ret.build_index()
    store = TraceStore(tmp_path / "api_traces.db")

    app = create_app(config=cfg, registry=reg, retriever=ret, trace_store=store)
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "degraded"
    assert health.json()["ollama_reachable"] is False
    assert "unreachable" in health.json()["ollama_error"].lower()

    resp = client.post(
        "/query",
        json={"text": "What is the chemical symbol for potassium?", "budget": "balanced"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["error_summary"] is None
    assert body["warning"] is None
    assert body["trace"]["final_answer"] == "FINAL: K"
    assert body["trace"]["stop_reason"] == StopReason.CONFIDENCE_MET.value

    trace_id = body["trace"]["trace_id"]
    listed = client.get("/traces")
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["trace_id"] == trace_id

    fetched = client.get(f"/traces/{trace_id}")
    assert fetched.status_code == 200
    assert fetched.json()["trace_id"] == trace_id
    assert client.get("/traces/nonexistent").status_code == 404

    bench = client.get("/benchmark", params={"split": "test"})
    assert bench.status_code == 200
    bench_json = bench.json()
    assert bench_json["n_queries"] == 60
    assert len(bench_json["summaries"]) == 7


def test_api_handles_ollama_down_and_timeout_readably(tmp_path: Path) -> None:
    cfg = load_config()
    reg_down = ModelRegistry(
        config=cfg,
        chat_models={"small": _FakeChat("small", fail_msg="ConnectError: Connection refused")},
        embeddings=_FakeEmbed(fail=True),
    )
    ret = HybridRetriever(reg_down.embeddings)
    store = TraceStore(tmp_path / "err_traces.db")
    client_down = TestClient(
        create_app(config=cfg, registry=reg_down, retriever=ret, trace_store=store)
    )

    resp_down = client_down.post(
        "/query",
        json={"text": "What is the capital of Canada?", "budget": "fast"},
    )
    assert resp_down.status_code == 200
    data_down = resp_down.json()
    assert data_down["trace"]["has_errors"] is True
    assert data_down["trace"]["low_confidence"] is True
    assert data_down["trace"]["stop_reason"] == StopReason.MODEL_ERROR.value
    assert "ConnectError" in data_down["error_summary"]
    assert "Low confidence" in data_down["warning"]

    reg_timeout = ModelRegistry(
        config=cfg,
        chat_models={
            "small": _FakeChat("small", fail_msg="Timeout after 30.0s", timed_out=True)
        },
        embeddings=_FakeEmbed(),
    )
    client_timeout = TestClient(
        create_app(
            config=cfg,
            registry=reg_timeout,
            retriever=HybridRetriever(reg_timeout.embeddings),
            trace_store=store,
        )
    )
    resp_to = client_timeout.post(
        "/query",
        json={"text": "What is 2 + 2?", "budget": "fast"},
    )
    assert resp_to.status_code == 200
    data_to = resp_to.json()
    assert data_to["trace"]["has_errors"] is True
    assert "Timed out" in data_to["error_summary"]


def test_dashboard_compiles_cleanly() -> None:
    ui_path = Path(__file__).resolve().parents[1] / "ui" / "dashboard.py"
    py_compile.compile(str(ui_path), doraise=True)
