"""Diagnosis dispatcher mapping execution context to confidence scores and actions."""

from __future__ import annotations

from typing import Any

from app.confidence.checks import (
    check_agreement,
    check_code,
    check_docs,
    check_math,
)
from app.core.config import AppConfig
from app.core.models import (
    Diagnosis,
    DiagnosisCode,
    Estimate,
    NodeResult,
    Query,
    TaskType,
)


def diagnose_state(
    query: Query,
    estimate: Estimate,
    results: list[NodeResult],
    context: dict[str, Any],
    config: AppConfig,
) -> Diagnosis:
    """Assess confidence and diagnose failure causes for the latest execution step."""
    target_node_id = context.get("latest_model_node_id") or (
        results[-1].node_id if results else "n0"
    )
    last_result = results[-1] if results else None

    if last_result is not None and not last_result.success and last_result.node_type.value == "model":
        return Diagnosis(
            node_id=last_result.node_id,
            score=0.0,
            code=DiagnosisCode.MODEL_ERROR,
            evidence={"error": last_result.error, "timed_out": last_result.timed_out},
            recommended_action="escalate_model",
        )

    verified_for = context.get("verified_for_node_id")
    verify_result = (
        context.get("latest_verify_result")
        if verified_for == context.get("latest_model_node_id")
        else None
    )

    if estimate.task_type == TaskType.MATH or (
        estimate.task_type == TaskType.IMAGE and context.get("image_subtask") == "math"
    ):
        model_out = context.get("latest_math_model_output") or context.get("latest_answer", "")
        return check_math(
            node_id=target_node_id,
            model_output=model_out,
            calc_result=context.get("calc_result"),
            verify_result=verify_result,
            cfg=config.confidence,
        )

    if estimate.task_type == TaskType.CODE:
        careful_thresh = config.budgets["careful"].confidence_threshold
        return check_code(
            node_id=target_node_id,
            code_text=context.get("latest_answer", ""),
            example_tests=query.example_tests,
            code_run_result=context.get("code_run_result"),
            verify_result=verify_result,
            cfg=config.confidence,
            careful_threshold=careful_thresh,
        )

    if estimate.task_type == TaskType.DOCS or context.get("retrieved_chunks"):
        return check_docs(
            node_id=target_node_id,
            answer_text=context.get("latest_answer", ""),
            retrieved_chunks=context.get("retrieved_chunks") or [],
            calc_result=context.get("calc_result"),
            verify_result=verify_result,
            cfg=config.confidence,
            query_text=query.text,
        )

    return check_agreement(
        node_id=target_node_id,
        primary_answer=context.get("latest_answer", ""),
        second_answer=context.get("agreement_sample_output"),
        verify_result=verify_result,
        cfg=config.confidence,
    )
