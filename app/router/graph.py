"""Initial computation graph builder and dynamic node helpers."""

from __future__ import annotations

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
)


def append_node(
    nodes: list[Node],
    node_type: NodeType,
    target: str,
    reason: str,
    params: dict[str, Any] | None = None,
) -> Node:
    """Append a uniquely numbered Node to an existing graph."""
    node = Node(
        node_id=f"n{len(nodes) + 1}",
        node_type=node_type,
        target=target,
        reason=reason,
        params=params or {},
    )
    nodes.append(node)
    return node


def _starting_model_tier(estimate: Estimate, query: Query, config: AppConfig) -> str:
    order = config.get_escalation_order(estimate.task_type.value)
    if not order:
        return "small"
    if (
        estimate.task_type != TaskType.CODE
        and query.budget == BudgetMode.CAREFUL
        and estimate.difficulty >= config.estimator.difficulty.hard_min
        and len(order) > 1
        and order[1] != "strong"
    ):
        return order[1]
    return order[0]


def build_initial_graph(
    query: Query,
    estimate: Estimate,
    config: AppConfig,
) -> list[Node]:
    """Generate the starting Node graph for a Query and its Estimate."""
    nodes: list[Node] = []
    start_model = _starting_model_tier(estimate, query, config)
    easy_max = config.estimator.difficulty.easy_max

    if estimate.task_type == TaskType.IMAGE:
        append_node(
            nodes,
            NodeType.OCR,
            "tesseract",
            "Image input provided; extract text with OCR first.",
        )
        append_node(
            nodes,
            NodeType.MODEL,
            start_model,
            f"Answer query from OCR text using {start_model}.",
        )

    elif estimate.task_type == TaskType.DOCS:
        append_node(
            nodes,
            NodeType.RETRIEVE,
            "bm25_faiss",
            "Corpus retrieval probe matched; fetch top supporting chunks.",
            params={"top_k": config.estimator.retrieval_probe.top_k},
        )
        append_node(
            nodes,
            NodeType.MODEL,
            start_model,
            f"Synthesize grounded answer from retrieved chunks using {start_model}.",
        )
        if "calculator" in estimate.capabilities and query.budget != BudgetMode.FAST:
            append_node(
                nodes,
                NodeType.TOOL,
                "calculator",
                "Docs query requires quantitative calculation; verify arithmetic.",
            )

    elif estimate.task_type == TaskType.MATH:
        append_node(
            nodes,
            NodeType.MODEL,
            start_model,
            f"Initial math reasoning via {start_model}.",
        )
        if estimate.difficulty >= easy_max and query.budget != BudgetMode.FAST:
            append_node(
                nodes,
                NodeType.TOOL,
                "calculator",
                "Multi-step or harder math; evaluate arithmetic deterministically.",
            )

    elif estimate.task_type == TaskType.CODE:
        append_node(
            nodes,
            NodeType.MODEL,
            start_model,
            f"Generate Python solution via {start_model}.",
        )
        if query.example_tests or estimate.difficulty >= easy_max:
            append_node(
                nodes,
                NodeType.TOOL,
                "code_runner",
                "Check syntax and visible example tests in subprocess.",
            )

    else:
        append_node(
            nodes,
            NodeType.MODEL,
            start_model,
            f"Direct answer generation via {start_model}.",
        )

    if estimate.risk == RiskLevel.HIGH or query.budget == BudgetMode.CAREFUL:
        append_node(
            nodes,
            NodeType.VERIFY,
            "verifier",
            "High-risk query or careful budget forces verification.",
        )

    return nodes
