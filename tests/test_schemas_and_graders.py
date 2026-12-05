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
        combined = "\n".join(
            (DOCS_DIR / name.strip()).read_text(encoding="utf-8")
            for name in c.source_doc.split("+")
        )
        parts = [s.strip() for s in c.source_sentence.split(". ") if s.strip()]
        assert all(part in combined for part in parts)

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
    assert grade_case(math_case, "Answer: 2280.96 or 2100.00").passed is False
    assert grade_case(math_case, "#### 2280.96 / 2100").passed is False

    # Code (including passing example_tests but failing hidden_tests, and repeated spaces on code_012)
    code_003 = cases["code_003"]
    assert grade_case(code_003, f"```python\n{code_003.reference_solution}\n```").passed is True
    cheating_solution = (
        "def rotate_matrix_90(matrix: list[list[int]]) -> list[list[int]]:\n"
        "    return [[3, 1], [4, 2]] if matrix else []\n"
    )
    assert grade_case(code_003, cheating_solution).passed is False
    assert grade_case(code_003, "def rotate_matrix_90(m): syntax error").passed is False

    code_012 = cases["code_012"]
    assert "repeated spaces" in code_012.text
    assert grade_case(code_012, code_012.reference_solution or "").passed is True
    naive_split = "def reverse_words(sentence: str) -> str:\n    return ' '.join(sentence.split(' ')[::-1])\n"
    assert grade_case(code_012, naive_split).passed is False

    # Docs: required_terms require ALL slots, fair variants allowed, partial rejected
    docs_023 = cases["docs_023"]
    assert grade_case(docs_023, "It lasted 42 minutes due to a 120s timeout.").passed is True
    assert grade_case(docs_023, "It lasted 42 minutes.").passed is False
    assert grade_case(docs_023, "The timeout was 120 seconds.").passed is False
    assert grade_case(docs_023, "It lasted 42 minutes or 15 minutes with a 120s timeout.").passed is False

    docs_024 = cases["docs_024"]
    assert grade_case(docs_024, "Onboarding takes six weeks and Week 5 runs shadow telemetry.").passed is True
    assert grade_case(docs_024, "Onboarding takes six weeks.").passed is False

    # Chat: whole-token/number matching, no substring false positives, reject multi-candidate lists
    chat_001 = cases["chat_001"]
    assert grade_case(chat_001, "The chemical symbol for gold is Au.").passed is True
    assert grade_case(chat_001, "It is shiny because of electrons.").passed is False
    assert grade_case(chat_001, "Au or Ag").passed is False
    assert grade_case(chat_001, "Au/Ag").passed is False
    assert grade_case(chat_001, "Au, Ag, or Cu").passed is False
    assert grade_case(chat_001, "1. Au\n2. Ag").passed is False

    chat_004 = cases["chat_004"]
    assert grade_case(chat_004, "greater than 50%").passed is True
    assert grade_case(chat_004, "Either greater than 50% or less than 50%.").passed is False

    chat_015 = cases["chat_015"]
    assert grade_case(chat_015, "5 minutes").passed is True
    assert grade_case(chat_015, "15 minutes").passed is False
    assert grade_case(chat_015, "5.5 minutes").passed is False

    chat_019 = cases["chat_019"]
    assert grade_case(chat_019, "git switch -c feature").passed is True
    assert grade_case(chat_019, "git checkout -b feature").passed is False

    chat_025 = cases["chat_025"]
    assert grade_case(chat_025, "Use the ast module.").passed is True
    assert grade_case(chat_025, "It is the last module in the pipeline.").passed is False
    assert grade_case(chat_025, "Use fast evaluation.").passed is False

    # FINAL: line grading isolates working steps from final answer
    assert grade_case(
        chat_001,
        "Thinking: gold could be Au or Ag. Wait, silver is Ag, gold is Au.\nFINAL: Au",
    ).passed is True
    assert grade_case(
        math_case,
        "Step 1: 2400 * 0.88 = 2112 (or maybe 2100). Step 2: 2112 * 1.08 = 2280.96.\nFINAL: $2,280.96",
    ).passed is True

    # chat_022 requires ALL four ACID terms
    chat_022 = cases["chat_022"]
    assert grade_case(chat_022, "FINAL: Atomicity, Consistency, Isolation, Durability").passed is True
    assert grade_case(chat_022, "FINAL: Atomicity, Consistency, Isolation").passed is False

    # chat_009 / chat_012 accept O(logn) and O(log2 n)
    for cid in ("chat_009", "chat_012"):
        assert grade_case(cases[cid], "FINAL: O(log n)").passed is True
        assert grade_case(cases[cid], "FINAL: O(logn)").passed is True
        assert grade_case(cases[cid], "FINAL: O(log2 n)").passed is True

    assert "total dollar value of these benefits" in cases["docs_012"].text

    # LaTeX fraction and general FINAL / fallback rule
    assert grade_case(cases["chat_003"], "FINAL: \\(\\frac{1}{6}\\)").passed is True
    assert grade_case(
        cases["math_009"],
        "Using inclusion-exclusion, 66 + 40 - 13 = 93 for numbers divisible by 3 or 5.\nFINAL: 93",
    ).passed is True
    assert grade_case(
        cases["math_009"],
        "The total count is 93.",
    ).passed is True


def test_whole_number_zero_does_not_match_100_or_decimals() -> None:
    zero_case = EvalCase(
        query_id="zero_test",
        task_type="chat",
        split="tuning",
        difficulty="easy",
        risk=RiskLevel.LOW,
        text="What is the freezing point of water in Celsius?",
        gold_answer="0",
    )
    assert grade_case(zero_case, "0").passed is True
    assert grade_case(zero_case, "0°C").passed is True
    assert grade_case(zero_case, "100").passed is False
    assert grade_case(zero_case, "100.0").passed is False
    assert grade_case(zero_case, "0.5").passed is False
    assert grade_case(zero_case, "-0").passed is False

