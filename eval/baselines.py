"""Baseline pipelines and static Oracle path definitions for Phase 5 benchmarking."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.config import AppConfig
from app.core.models import (
    BudgetMode,
    Estimate,
    Node,
    NodeType,
    Query,
    RiskLevel,
    TaskType,
    Trace,
)
from app.models.registry import ModelRegistry
from app.router.executor import GraphExecutor
from app.tools.retrieval import HybridRetriever


@dataclass(frozen=True)
class PathSpec:
    """Named static execution path for baselines and Oracle evaluation."""

    name: str
    nodes: tuple[tuple[NodeType, str, dict[str, Any]], ...]
    quantitative_only: bool = False


# Explicitly documented Oracle candidate paths (9 static graphs).
# Note: NeuroRoute can additionally execute dynamic repair/grounded-retry paths
# outside this static set.
ORACLE_PATH_SPECS: tuple[PathSpec, ...] = (
    PathSpec(
        name="always-small",
        nodes=((NodeType.MODEL, "small", {}),),
    ),
    PathSpec(
        name="small+calc",
        nodes=(
            (NodeType.MODEL, "small", {}),
            (NodeType.TOOL, "calculator", {"adopt_calc": True}),
        ),
        quantitative_only=True,
    ),
    PathSpec(
        name="retrieval+small",
        nodes=(
            (NodeType.RETRIEVE, "bm25_faiss", {"top_k": 3}),
            (NodeType.MODEL, "small", {}),
        ),
    ),
    PathSpec(
        name="retrieval+small+calc",
        nodes=(
            (NodeType.RETRIEVE, "bm25_faiss", {"top_k": 3}),
            (NodeType.MODEL, "small", {}),
            (NodeType.TOOL, "calculator", {"adopt_calc": True}),
        ),
        quantitative_only=True,
    ),
    PathSpec(
        name="always-medium",
        nodes=((NodeType.MODEL, "medium", {}),),
    ),
    PathSpec(
        name="medium+calc",
        nodes=(
            (NodeType.MODEL, "medium", {}),
            (NodeType.TOOL, "calculator", {"adopt_calc": True}),
        ),
        quantitative_only=True,
    ),
    PathSpec(
        name="retrieval+medium",
        nodes=(
            (NodeType.RETRIEVE, "bm25_faiss", {"top_k": 3}),
            (NodeType.MODEL, "medium", {}),
        ),
    ),
    PathSpec(
        name="retrieval+medium+calc",
        nodes=(
            (NodeType.RETRIEVE, "bm25_faiss", {"top_k": 3}),
            (NodeType.MODEL, "medium", {}),
            (NodeType.TOOL, "calculator", {"adopt_calc": True}),
        ),
        quantitative_only=True,
    ),
    PathSpec(
        name="fixed",
        nodes=(
            (NodeType.RETRIEVE, "bm25_faiss", {"top_k": 3}),
            (NodeType.MODEL, "medium", {}),
            (NodeType.VERIFY, "verifier", {}),
        ),
    ),
)

BASELINE_NAMES: tuple[str, ...] = (
    "always-small",
    "always-medium",
    "retrieval+small",
    "retrieval+medium",
    "fixed",
)


def _neutral_estimate(task_type: TaskType) -> Estimate:
    """Neutral Estimate for baseline execution (no router tuning or hidden labels)."""
    return Estimate(
        task_type=task_type,
        difficulty=0.5,
        risk=RiskLevel.LOW,
        capabilities=[],
        reasons=["Baseline static path"],
    )


def build_nodes_from_spec(spec: PathSpec) -> list[Node]:
    """Instantiate typed Node objects for a static PathSpec."""
    nodes: list[Node] = []
    for idx, (node_type, target, params) in enumerate(spec.nodes, start=1):
        nodes.append(
            Node(
                node_id=f"n{idx}",
                node_type=node_type,
                target=target,
                reason=f"Static path '{spec.name}'",
                params=dict(params),
            )
        )
    return nodes


def run_static_path(
    spec: PathSpec,
    query: Query,
    task_type_hint: TaskType,
    executor: GraphExecutor,
) -> Trace:
    """Execute one static PathSpec cleanly through GraphExecutor."""
    nodes = build_nodes_from_spec(spec)
    estimate = _neutral_estimate(task_type_hint)
    return executor.execute_graph(query, estimate, nodes)


def warmup_all_models(registry: ModelRegistry) -> None:
    """Warm up configured local Ollama models before timed benchmark runs."""
    registry.embeddings.warmup()
    for tier in ("small", "medium", "verifier"):
        if registry.has_chat(tier):
            registry.get_chat(tier).warmup()
