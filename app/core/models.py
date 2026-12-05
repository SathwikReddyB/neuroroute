"""Typed core data models for NeuroRoute queries, graphs, diagnoses, and traces."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


FORBIDDEN_QUERY_METADATA_KEYS = frozenset(
    {
        "gold_answer",
        "hidden_tests",
        "reference_solution",
        "expected",
        "expected_answer",
        "answer",
        "source_sentence",
    }
)


class TaskType(str, Enum):
    """Supported input task categories."""

    CHAT = "chat"
    MATH = "math"
    CODE = "code"
    DOCS = "docs"
    IMAGE = "image"


class BudgetMode(str, Enum):
    """User-selectable latency/cost/confidence tradeoff preset."""

    FAST = "fast"
    BALANCED = "balanced"
    CAREFUL = "careful"


class RiskLevel(str, Enum):
    """Query risk classification. High risk forces verification."""

    LOW = "low"
    HIGH = "high"


class NodeType(str, Enum):
    """Executable node categories in a NeuroRoute computation graph."""

    MODEL = "model"
    RETRIEVE = "retrieve"
    TOOL = "tool"
    OCR = "ocr"
    VERIFY = "verify"


class DiagnosisCode(str, Enum):
    """Root-cause diagnoses produced by confidence checks."""

    OK = "OK"
    MISSING_FACTS = "MISSING_FACTS"
    CALCULATION_ERROR = "CALCULATION_ERROR"
    CODE_FAILS_CHECKS = "CODE_FAILS_CHECKS"
    UNSUPPORTED_CLAIM = "UNSUPPORTED_CLAIM"
    LOW_AGREEMENT = "LOW_AGREEMENT"
    BUDGET_EXHAUSTED = "BUDGET_EXHAUSTED"
    MODEL_ERROR = "MODEL_ERROR"


class StopReason(str, Enum):
    """Reasons the escalation controller terminates execution."""

    CONFIDENCE_MET = "CONFIDENCE_MET"
    BUDGET_EXHAUSTED = "BUDGET_EXHAUSTED"
    MAX_STEPS = "MAX_STEPS"
    NO_IMPROVEMENT = "NO_IMPROVEMENT"
    NO_FURTHER_ACTION = "NO_FURTHER_ACTION"
    MODEL_ERROR = "MODEL_ERROR"


class Query(BaseModel):
    """Router-visible input query. Must never carry gold answers or hidden tests."""

    model_config = ConfigDict(extra="forbid")

    query_id: str = Field(default_factory=lambda: uuid4().hex[:12])
    text: str = Field(min_length=1)
    image_path: str | None = None
    budget: BudgetMode = BudgetMode.BALANCED
    example_tests: list[str] = Field(default_factory=list)
    metadata: dict[str, str | int | float | bool] = Field(default_factory=dict)

    @field_validator("metadata")
    @classmethod
    def _reject_leakage_keys(
        cls, value: dict[str, str | int | float | bool]
    ) -> dict[str, str | int | float | bool]:
        leaked = FORBIDDEN_QUERY_METADATA_KEYS.intersection(
            k.lower() for k in value.keys()
        )
        if leaked:
            raise ValueError(
                f"Query.metadata cannot contain evaluation-only keys: {sorted(leaked)}"
            )
        return value


class Estimate(BaseModel):
    """Rule-based complexity and capability estimate for a query."""

    task_type: TaskType
    difficulty: float = Field(ge=0.0, le=1.0)
    risk: RiskLevel
    capabilities: list[str] = Field(default_factory=list)
    reasons: list[str] = Field(default_factory=list)
    probe_ran: bool = False
    probe_latency_ms: float = 0.0
    probe_load_duration_ms: float = 0.0
    probe_inference_latency_ms: float = 0.0
    probe_cost_units_estimate: float = 0.0
    probe_top_vector_score: float = 0.0
    probe_top_bm25_score: float = 0.0
    probe_top_doc: str | None = None
    probe_chunks: list[dict[str, Any]] = Field(default_factory=list)


class Node(BaseModel):
    """A single planned or dynamically inserted execution step."""

    node_id: str
    node_type: NodeType
    target: str
    reason: str
    params: dict[str, Any] = Field(default_factory=dict)


class NodeResult(BaseModel):
    """Recorded output, timings, and estimated cost of executing one Node."""

    node_id: str
    node_type: NodeType
    target: str
    success: bool
    timed_out: bool = False
    output: str = ""
    artifacts: dict[str, Any] = Field(default_factory=dict)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    load_duration_ms: float = 0.0
    inference_latency_ms: float = 0.0
    cost_units_estimate: float = 0.0
    error: str | None = None


class Diagnosis(BaseModel):
    """Confidence assessment and root-cause diagnosis linked to a specific Node."""

    node_id: str
    score: float = Field(ge=0.0, le=1.0)
    code: DiagnosisCode
    evidence: dict[str, Any] = Field(default_factory=dict)
    recommended_action: str | None = None


class Trace(BaseModel):
    """Complete execution trace read by the API, Streamlit dashboard, and benchmark."""

    trace_id: str = Field(default_factory=lambda: uuid4().hex)
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    query: Query
    estimate: Estimate
    nodes: list[Node] = Field(default_factory=list)
    results: list[NodeResult] = Field(default_factory=list)
    diagnoses: list[Diagnosis] = Field(default_factory=list)
    escalations: list[str] = Field(default_factory=list)
    final_answer: str = ""
    final_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    low_confidence: bool = False
    has_errors: bool = False
    stop_reason: StopReason
    total_latency_ms: float = 0.0
    total_load_duration_ms: float = 0.0
    total_inference_latency_ms: float = 0.0
    total_cost_units_estimate: float = 0.0
