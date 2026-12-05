"""Phase 2 tests for restricted AST calculator, subprocess code runner, and hybrid retrieval."""

from __future__ import annotations

import hashlib
from typing import Sequence

from app.models.base import BaseEmbeddingModel, EmbeddingResponse
from app.tools.calculator import evaluate_expression
from app.tools.code_runner import run_python_code
from app.tools.retrieval import HybridRetriever


# --- Calculator tests ---

def test_calculator_valid_expressions() -> None:
    r1 = evaluate_expression("2400 * 0.88 * 1.08")
    assert r1.success is True
    assert abs(float(r1.value) - 2280.96) < 1e-9

    r2 = evaluate_expression("sqrt(81) + round(3.6) - abs(-2)")
    assert r2.success is True
    assert r2.value == 11

    r3 = evaluate_expression("(18 * 24 + 12 * 35) * 0.75")
    assert r3.success is True
    assert r3.value == 639


def test_calculator_rejects_imports_attributes_and_huge_exponents() -> None:
    for expr in (
        "__import__('os').system('echo hi')",
        "import os",
        "(1).__class__.__base__",
        "pi.real",
        "math.sqrt(4)",
        "2 ** 100000000",
        "10 ** 500",
        "2 ** 1001",
        "9 ** 9 ** 9",
        "True + 1",
        "1 / 0",
        "[x for x in (1, 2)]",
        "lambda x: x + 1",
    ):
        res = evaluate_expression(expr)
        assert res.success is False, f"Calculator unexpectedly allowed: {expr}"
        assert res.error is not None


# --- Code runner tests ---

def test_code_runner_passes_and_handles_failures() -> None:
    ok = run_python_code(
        "```python\ndef add(a, b):\n    return a + b\n```",
        ["assert add(2, 3) == 5"],
    )
    assert ok.success is True
    assert ok.syntax_ok is True
    assert ok.timed_out is False
    assert ok.returncode == 0

    fail = run_python_code(
        "def add(a, b):\n    return a - b",
        ["assert add(2, 3) == 5"],
    )
    assert fail.success is False
    assert fail.syntax_ok is True
    assert fail.timed_out is False
    assert fail.returncode != 0
    assert "AssertionError" in (fail.error or "")


def test_code_runner_syntax_error_timeout_and_infinite_loop() -> None:
    bad_syntax = run_python_code("def broken(:\n    return 1")
    assert bad_syntax.success is False
    assert bad_syntax.syntax_ok is False
    assert "SyntaxError" in (bad_syntax.error or "")

    infinite_loop = run_python_code(
        "while True:\n    pass",
        timeout_s=0.3,
    )
    assert infinite_loop.success is False
    assert infinite_loop.syntax_ok is True
    assert infinite_loop.timed_out is True

    sleep_timeout = run_python_code(
        "import time\ntime.sleep(2.0)",
        timeout_s=0.2,
    )
    assert sleep_timeout.success is False
    assert sleep_timeout.timed_out is True


# --- Hybrid retrieval unit tests ---

class _DeterministicFakeEmbedding(BaseEmbeddingModel):
    """Deterministic unit-test embedding based on hashed token counts."""

    model_key = "embeddings"
    model_name = "fake-hash-embed"

    def __init__(self, fail: bool = False) -> None:
        self._fail = fail

    def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        if self._fail:
            return EmbeddingResponse(
                model_key=self.model_key,
                model_name=self.model_name,
                success=False,
                error="Simulated offline embedding",
            )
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
            success=True,
        )


def test_hybrid_retriever_unit_and_bm25_fallback() -> None:
    hybrid = HybridRetriever(embedding_model=_DeterministicFakeEmbedding(fail=False))
    res = hybrid.retrieve("AES-256-GCM encryption at rest", top_k=3)
    assert res.success is True
    assert res.vector_used is True
    assert len(res.chunks) == 3
    assert res.chunks[0].source_doc == "05_security_and_compliance.md"

    bm25_only = HybridRetriever(embedding_model=_DeterministicFakeEmbedding(fail=True))
    fallback = bm25_only.retrieve("VG-Edge-400 local flash buffer 72 hours", top_k=3)
    assert fallback.success is True
    assert fallback.vector_used is False
    assert fallback.chunks[0].source_doc == "07_hardware_gateway.md"
