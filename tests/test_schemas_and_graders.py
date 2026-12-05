"""Phase 1 tests: core schemas, no-leakage invariants, SQLite traces, eval dataset, and graders."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.models import (
    BudgetMode,
    Diagnosis,
    DiagnosisCode,
    Estimate,
    Node,
    NodeResult,
    NodeType,
    Query,
    RiskLevel,
    StopReason,
    TaskType,
    Trace,
)
from app.core.traces import TraceStore
from eval.graders import grade_case
from eval.schemas import EvalCase


EVAL_DIR = Path(__file__).resolve().parents[1] / "eval"
QUERIES_PATH = EVAL_DIR / "queries.jsonl"
DOCS_DIR = EVAL_DIR / "docs"


def _load_eval_cases() -> list[EvalCase]:
    lines = [
        line.strip()
        for line in QUERIES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return [EvalCase.model_validate_json(line) for line in lines]


def test_query_blocks_gold_answers_and_hidden_tests() -> None:
    with pytest.raises(ValidationError):
        Query(text="2+2?", gold_answer="4")  # type: ignore[call-arg]

    with pytest.raises(ValidationError):
        Query(text="2+2?", metadata={"gold_answer": "4"})

    with pytest.raises(ValidationError):
        Query(text="write fn", metadata={"hidden_tests": "assert fn() == 1"})


def test_eval_case_to_query_has_no_leakage() -> None:
    case = EvalCase(
        query_id="code_x",
        task_type="code",
        split="test",
        difficulty="easy",
        risk=RiskLevel.LOW,
        text="Write f(x) returning x + 1",
        gold_answer="def f(x): return x + 1",
        example_tests=["assert f(1) == 2"],
        hidden_tests=["assert f(10) == 11"],
        reference_solution="def f(x): return x + 1",
    )
    query = case.to_query(budget=BudgetMode.FAST)
    dumped = query.model_dump_json()
    assert query.example_tests == ["assert f(1) == 2"]
    assert "assert f(10) == 11" not in dumped
    assert "return x + 1" not in dumped
    assert "split" not in dumped


def test_risk_level_and_diagnosis_node_link() -> None:
    assert [r.value for r in RiskLevel] == ["low", "high"]
    diag = Diagnosis(
        node_id="n1",
        score=0.45,
        code=DiagnosisCode.MODEL_ERROR,
        evidence={"error": "ReadTimeout"},
        recommended_action="retry_or_escalate",
    )
    assert diag.node_id == "n1"
    assert diag.code == DiagnosisCode.MODEL_ERROR


def test_trace_store_roundtrip(tmp_path: Path) -> None:
    db_path = tmp_path / "test_traces.db"
    store = TraceStore(db_path)

    trace = Trace(
        trace_id="trace_abc",
        query=Query(query_id="q1", text="What is 2+2?"),
        estimate=Estimate(
            task_type=TaskType.MATH,
            difficulty=0.1,
            risk=RiskLevel.LOW,
            capabilities=["calculator"],
            reasons=["arithmetic detected"],
        ),
        nodes=[
            Node(
                node_id="n1",
                node_type=NodeType.MODEL,
                target="small",
                reason="easy query",
            )
        ],
        results=[
            NodeResult(
                node_id="n1",
                node_type=NodeType.MODEL,
                target="small",
                success=True,
                output="4",
                total_tokens=15,
                latency_ms=120.5,
                load_duration_ms=2.5,
                inference_latency_ms=118.0,
                cost_units_estimate=15.0,
            )
        ],
        diagnoses=[
            Diagnosis(
                node_id="n1",
                score=0.95,
                code=DiagnosisCode.OK,
                evidence={"matched": True},
            )
        ],
        final_answer="4",
        final_confidence=0.95,
        low_confidence=False,
        has_errors=False,
        stop_reason=StopReason.CONFIDENCE_MET,
        total_latency_ms=120.5,
        total_load_duration_ms=2.5,
        total_inference_latency_ms=118.0,
        total_cost_units_estimate=15.0,
    )
    store.save(trace)

    loaded = store.get("trace_abc")
    assert loaded is not None
    assert loaded.trace_id == "trace_abc"
    assert loaded.diagnoses[0].node_id == "n1"
    assert loaded.total_load_duration_ms == 2.5
    assert loaded.total_inference_latency_ms == 118.0

    recent = store.list_recent(limit=10)
    assert len(recent) == 1
    assert recent[0].trace_id == "trace_abc"


def test_dataset_balance_split_and_integrity() -> None:
    cases = _load_eval_cases()
    assert len(cases) == 100
    assert len({c.query_id for c in cases}) == 100

    for task_type in ("math", "docs", "code", "chat"):
        subset = [c for c in cases if c.task_type == task_type]
        assert len(subset) == 25
        assert sum(1 for c in subset if c.split == "tuning") == 10
        assert sum(1 for c in subset if c.split == "test") == 15

    docs_cases = [c for c in cases if c.task_type == "docs"]
    for c in docs_cases:
        assert c.source_doc and c.source_sentence
        doc_text = (DOCS_DIR / c.source_doc).read_text(encoding="utf-8")
        parts = [s.strip() for s in c.source_sentence.split(". ") if s.strip()]
        assert all(part in doc_text for part in parts)

    code_cases = [c for c in cases if c.task_type == "code"]
    for c in code_cases:
        assert len(c.example_tests) >= 1
        assert len(c.hidden_tests) >= 2
        assert c.reference_solution
        res = grade_case(c, c.reference_solution)
        assert res.passed, f"{c.query_id} failed: {res.reason}"


def test_graders_accept_right_and_reject_wrong() -> None:
    cases = {c.query_id: c for c in _load_eval_cases()}

    # Math
    math_case = cases["math_005"]
    assert grade_case(math_case, "Final answer: $2,280.96").passed is True
    assert grade_case(math_case, "#### 2280.96").passed is True
    assert grade_case(math_case, "The final invoice is 2100.00").passed is False
    assert grade_case(math_case, "I cannot solve this.").passed is False

    # Code (including passing example_tests but failing hidden_tests!)
    code_case = cases["code_002"]
    assert grade_case(code_case, f"```python\n{code_case.reference_solution}\n```").passed is True
    cheating_solution = (
        "def is_palindrome(s: str) -> bool:\n"
        "    return s == 'A man, a plan, a canal: Panama'\n"
    )
    assert grade_case(code_case, cheating_solution).passed is False
    assert grade_case(code_case, "def is_palindrome(s): syntax error here").passed is False

    # Docs
    docs_case = cases["docs_003"]
    assert grade_case(docs_case, "The Growth plan costs $1,850 per month.").passed is True
    assert grade_case(docs_case, "The Growth plan costs 1850.").passed is True
    assert grade_case(docs_case, "The Growth plan costs $490 per month.").passed is False

    # Chat (and boundary check so 'Au' does not match 'because')
    chat_case = cases["chat_001"]
    assert grade_case(chat_case, "The chemical symbol for gold is Au.").passed is True
    assert grade_case(chat_case, "It is shiny because of electrons.").passed is False
    assert grade_case(chat_case, "Ag").passed is False
