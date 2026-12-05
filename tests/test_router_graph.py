"""Phase 3 tests: estimator rules, no-leakage, graph paths, and executor error handling."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Sequence

from app.core.config import load_config
from app.core.models import (
    BudgetMode,
    NodeType,
    Query,
    RiskLevel,
    StopReason,
    TaskType,
)
from app.models.base import (
    BaseChatModel,
    BaseEmbeddingModel,
    EmbeddingResponse,
    ModelResponse,
)
from app.models.registry import ModelRegistry
from app.router.estimator import ComplexityEstimator
from app.router.executor import GraphExecutor
from app.router.graph import build_initial_graph
from app.tools.retrieval import HybridRetriever


class _FakeEmbedding(BaseEmbeddingModel):
    model_key = "embeddings"
    model_name = "fake-embed"

    def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        vectors: list[list[float]] = []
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
            latency_ms=8.5,
            load_duration_ms=1.0,
            inference_latency_ms=7.5,
            cost_units_estimate=1.2,
            success=True,
        )


class _FakeChatModel(BaseChatModel):
    def __init__(self, key: str, *, fail: bool = False, timeout: bool = False) -> None:
        self.model_key = key
        self.model_name = f"fake-{key}"
        self._fail = fail
        self._timeout = timeout

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float | None = None,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> ModelResponse:
        if self._fail or self._timeout:
            return ModelResponse(
                model_key=self.model_key,
                model_name=self.model_name,
                latency_ms=120.0,
                inference_latency_ms=120.0,
                success=False,
                timed_out=self._timeout,
                error="Simulated timeout" if self._timeout else "Simulated error",
            )
        return ModelResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            text="FINAL: 42",
            total_tokens=20,
            latency_ms=25.0,
            load_duration_ms=1.0,
            inference_latency_ms=24.0,
            cost_units_estimate=20.0,
            success=True,
        )


def test_app_never_imports_eval_or_hidden_labels() -> None:
    import ast

    app_dir = Path(__file__).resolve().parents[1] / "app"
    for py_file in app_dir.rglob("*.py"):
        content = py_file.read_text(encoding="utf-8")
        tree = ast.parse(content)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("eval"), f"{py_file} imports {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("eval"), f"{py_file} imports {node.module}"
        assert "EvalCase" not in content, f"{py_file} references EvalCase"
        if py_file.name != "models.py":
            assert "gold_answer" not in content, f"{py_file} references gold_answer"
            assert "hidden_tests" not in content, f"{py_file} references hidden_tests"


def test_non_corpus_factual_question_does_not_trigger_retrieval() -> None:
    cfg = load_config()
    retriever = HybridRetriever(_FakeEmbedding())
    retriever.build_index()
    estimator = ComplexityEstimator(cfg, retriever=retriever)

    for text in (
        "What is the capital of France?",
        "Who painted the Mona Lisa?",
        "What is the boiling point of water in Celsius?",
    ):
        q = Query(text=text)
        est = estimator.estimate(q)
        assert est.task_type == TaskType.CHAT
        assert "retrieval" not in est.capabilities
        assert est.probe_ran is True
        assert est.probe_latency_ms > 0.0
        graph = build_initial_graph(q, est, cfg)
        assert all(n.node_type != NodeType.RETRIEVE for n in graph)


def test_mixed_queries_produce_distinct_graphs_and_high_risk_verifies() -> None:
    cfg = load_config()
    estimator = ComplexityEstimator(cfg, retriever=None)

    easy_chat = Query(text="What is the capital of France?", budget=BudgetMode.FAST)
    est_chat = estimator.estimate(easy_chat)
    g_chat = build_initial_graph(easy_chat, est_chat, cfg)
    assert [(n.node_type, n.target) for n in g_chat] == [(NodeType.MODEL, "small")]

    hard_math = Query(
        text="A store marks up a $120 item by 40%, then offers a 15% discount. What is the final selling price?",
        budget=BudgetMode.BALANCED,
    )
    est_math = estimator.estimate(hard_math)
    assert est_math.task_type == TaskType.MATH
    g_math = build_initial_graph(hard_math, est_math, cfg)
    assert [(n.node_type, n.target) for n in g_math] == [
        (NodeType.MODEL, "small"),
        (NodeType.TOOL, "calculator"),
    ]

    risky_math = Query(
        text="A patient requires 12 mg/kg of medication per day split into 3 equal doses. For a 75 kg patient, how many mg are in a single dose?",
        budget=BudgetMode.BALANCED,
    )
    est_risky = estimator.estimate(risky_math)
    assert est_risky.risk == RiskLevel.HIGH
    g_risky = build_initial_graph(risky_math, est_risky, cfg)
    assert (NodeType.VERIFY, "verifier") in [(n.node_type, n.target) for n in g_risky]

    code_q = Query(
        text="Write a Python function `double(x: int) -> int`.",
        example_tests=["assert double(3) == 6"],
    )
    est_code = estimator.estimate(code_q)
    assert est_code.task_type == TaskType.CODE
    g_code = build_initial_graph(code_q, est_code, cfg)
    assert [(n.node_type, n.target) for n in g_code] == [
        (NodeType.MODEL, "small"),
        (NodeType.TOOL, "code_runner"),
    ]

    img_q = Query(text="Read total from receipt", image_path="/tmp/receipt.png")
    est_img = estimator.estimate(img_q)
    assert est_img.task_type == TaskType.IMAGE
    g_img = build_initial_graph(img_q, est_img, cfg)
    assert [(n.node_type, n.target) for n in g_img] == [
        (NodeType.OCR, "tesseract"),
        (NodeType.MODEL, "small"),
    ]


def test_executor_records_model_timeout_and_probe_latency_without_crashing() -> None:
    cfg = load_config()
    retriever = HybridRetriever(_FakeEmbedding())
    retriever.build_index()
    estimator = ComplexityEstimator(cfg, retriever=retriever)

    q = Query(text="What is the capital of France?", budget=BudgetMode.FAST)
    est = estimator.estimate(q)
    graph = build_initial_graph(q, est, cfg)

    reg = ModelRegistry(
        config=cfg,
        chat_models={"small": _FakeChatModel("small", timeout=True)},
        embeddings=_FakeEmbedding(),
    )
    executor = GraphExecutor(reg, retriever=retriever)
    trace = executor.execute_graph(q, est, graph)

    assert trace.has_errors is True
    assert trace.low_confidence is True
    assert trace.stop_reason == StopReason.MODEL_ERROR
    assert trace.results[0].timed_out is True
    assert trace.total_latency_ms >= est.probe_latency_ms
    assert trace.total_cost_units_estimate >= est.probe_cost_units_estimate
