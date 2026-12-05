"""Diagnose-then-escalate controller coordinating adaptive NeuroRoute execution."""

from __future__ import annotations

import re
from typing import Any

from app.confidence.diagnosis import diagnose_state
from app.core.config import AppConfig, BudgetConfig
from app.core.models import (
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
from app.models.registry import ModelRegistry
from app.router.estimator import ComplexityEstimator
from app.router.executor import GraphExecutor
from app.router.graph import append_node, build_initial_graph
from app.tools.retrieval import HybridRetriever


class NeuroRouteController:
    """Runs estimator -> initial graph -> execute -> diagnose -> targeted escalation."""

    def __init__(
        self,
        config: AppConfig,
        registry: ModelRegistry,
        retriever: HybridRetriever | None = None,
    ) -> None:
        self._config = config
        self._registry = registry
        self._retriever = retriever
        self._estimator = ComplexityEstimator(config, retriever=retriever)
        self._executor = GraphExecutor(registry, retriever=retriever)

    def _totals(
        self,
        estimate: Estimate,
        results: list[NodeResult],
    ) -> tuple[float, float, float, float]:
        total_lat = round(
            estimate.probe_latency_ms + sum(r.latency_ms for r in results), 2
        )
        total_load = round(
            estimate.probe_load_duration_ms + sum(r.load_duration_ms for r in results), 2
        )
        total_infer = round(
            estimate.probe_inference_latency_ms
            + sum(r.inference_latency_ms for r in results),
            2,
        )
        total_cost = round(
            estimate.probe_cost_units_estimate
            + sum(r.cost_units_estimate for r in results),
            4,
        )
        return total_lat, total_load, total_infer, total_cost

    def _budget_exceeded(
        self,
        estimate: Estimate,
        results: list[NodeResult],
        budget_cfg: BudgetConfig,
    ) -> bool:
        total_lat, _, _, total_cost = self._totals(estimate, results)
        return (
            total_lat >= budget_cfg.max_latency_ms
            or total_cost >= budget_cfg.max_cost_units
        )

    def _next_model_tier(self, task_type: TaskType, current_tier: str | None) -> str | None:
        order = self._config.get_escalation_order(task_type.value)
        available = [tier for tier in order if self._registry.has_chat(tier)]
        if not available:
            return None
        if current_tier not in available:
            return available[0]
        idx = available.index(current_tier)
        if idx + 1 < len(available):
            return available[idx + 1]
        return None

    def _run_node(
        self,
        nodes: list[Node],
        results: list[NodeResult],
        query: Query,
        estimate: Estimate,
        context: dict[str, Any],
        node_type: NodeType,
        target: str,
        reason: str,
        params: dict[str, Any] | None = None,
    ) -> NodeResult:
        node = append_node(nodes, node_type, target, reason, params=params)
        res = self._executor.execute_node(node, query, estimate, context)
        results.append(res)
        return res

    def _ensure_agreement_sample(
        self,
        nodes: list[Node],
        results: list[NodeResult],
        query: Query,
        estimate: Estimate,
        context: dict[str, Any],
        budget_cfg: BudgetConfig,
    ) -> None:
        if estimate.task_type not in (TaskType.CHAT, TaskType.IMAGE):
            return
        if estimate.task_type == TaskType.IMAGE and context.get("image_subtask") == "math":
            return
        if context.get("retrieved_chunks"):
            return
        model_node_id = context.get("latest_model_node_id")
        if not model_node_id or not context.get("latest_answer"):
            return
        if context.get("agreement_for_node_id") == model_node_id:
            return
        if self._budget_exceeded(estimate, results, budget_cfg):
            return

        tier = context.get("latest_model_tier") or "small"
        if not self._registry.has_chat(tier):
            return
        base_seed = self._config.models[tier].seed or self._config.ollama.seed
        sample_seed = base_seed + self._config.confidence.agreement_seed_offset
        sample_temp = self._config.confidence.agreement_temperature

        res = self._run_node(
            nodes,
            results,
            query,
            estimate,
            context,
            NodeType.MODEL,
            tier,
            f"Independent second sample (temp={sample_temp}, seed={sample_seed}) for agreement check.",
            params={
                "sample_only": True,
                "temperature": sample_temp,
                "seed": sample_seed,
            },
        )
        if res.success:
            context["agreement_for_node_id"] = model_node_id

    def _plan_action(
        self,
        diag: Diagnosis,
        estimate: Estimate,
        context: dict[str, Any],
        attempted: set[str],
    ) -> tuple[str, dict[str, Any]] | None:
        current_tier = context.get("latest_model_tier") or "small"
        next_tier = self._next_model_tier(estimate.task_type, current_tier)

        if diag.code == DiagnosisCode.MISSING_FACTS:
            if "add_retrieval" not in attempted and not context.get("retrieved_chunks"):
                return "add_retrieval", {"tier": current_tier}
            if "expand_retrieval" not in attempted:
                return "expand_retrieval", {"tier": current_tier}
            if next_tier and f"escalate:{next_tier}" not in attempted:
                return f"escalate:{next_tier}", {"tier": next_tier}
            return None

        if diag.code == DiagnosisCode.CALCULATION_ERROR:
            calc_ok = bool((context.get("calc_result") or {}).get("calc_success"))
            if "add_calculator" not in attempted and not calc_ok:
                return "add_calculator", {}
            if next_tier and f"escalate:{next_tier}" not in attempted:
                return f"escalate:{next_tier}", {"tier": next_tier, "rerun_calc": not calc_ok}
            if (
                calc_ok
                and f"rerun_calc:{current_tier}" not in attempted
                and current_tier != "small"
            ):
                return f"rerun_calc:{current_tier}", {"tier": current_tier}
            return None

        if diag.code == DiagnosisCode.CODE_FAILS_CHECKS:
            if not any(a.startswith("repair:") for a in attempted):
                return f"repair:{current_tier}", {
                    "tier": current_tier,
                    "error": diag.evidence.get("error") or "Failed code checks",
                }
            if next_tier and f"escalate:{next_tier}" not in attempted:
                return f"escalate:{next_tier}", {"tier": next_tier, "rerun_code": True}
            return None

        if diag.code == DiagnosisCode.UNSUPPORTED_CLAIM:
            if "regenerate_grounded" not in attempted:
                return "regenerate_grounded", {"tier": current_tier}
            if "verify_evidence" not in attempted and self._registry.has_chat("verifier"):
                return "verify_evidence", {}
            if next_tier and f"escalate:{next_tier}" not in attempted:
                return f"escalate:{next_tier}", {"tier": next_tier}
            return None

        if diag.code in (DiagnosisCode.LOW_AGREEMENT, DiagnosisCode.MODEL_ERROR):
            if next_tier and f"escalate:{next_tier}" not in attempted:
                return f"escalate:{next_tier}", {"tier": next_tier}
            return None

        if diag.code == DiagnosisCode.OK:
            if (
                diag.recommended_action == "verify"
                and context.get("verified_for_node_id") != diag.node_id
                and f"verify:{diag.node_id}" not in attempted
                and self._registry.has_chat("verifier")
            ):
                return f"verify:{diag.node_id}", {}
            if (
                diag.recommended_action not in ("verify", None)
                and next_tier
                and f"escalate:{next_tier}" not in attempted
            ):
                return f"escalate:{next_tier}", {"tier": next_tier}
            return None

        return None

    def _execute_action(
        self,
        action_key: str,
        payload: dict[str, Any],
        nodes: list[Node],
        results: list[NodeResult],
        query: Query,
        estimate: Estimate,
        context: dict[str, Any],
    ) -> None:
        if action_key == "add_retrieval":
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.RETRIEVE,
                "bm25_faiss",
                "Diagnosis MISSING_FACTS: add hybrid retrieval.",
                params={"top_k": self._config.estimator.retrieval_probe.top_k, "force_refresh": True},
            )
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.MODEL,
                payload["tier"],
                "Regenerate answer using retrieved documents.",
            )
        elif action_key == "expand_retrieval":
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.RETRIEVE,
                "bm25_faiss",
                "Diagnosis MISSING_FACTS: expand retrieval to top_k=5.",
                params={"top_k": 5, "force_refresh": True},
            )
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.MODEL,
                payload["tier"],
                "Regenerate answer from expanded retrieved evidence.",
                params={"grounded_retry": True},
            )
        elif action_key == "add_calculator":
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.TOOL,
                "calculator",
                "Diagnosis CALCULATION_ERROR: evaluate expression via AST calculator.",
                params={"adopt_calc": False},
            )
        elif action_key.startswith("repair:"):
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.MODEL,
                payload["tier"],
                "Diagnosis CODE_FAILS_CHECKS: one repair using error text.",
                params={"repair_error": payload["error"]},
            )
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.TOOL,
                "code_runner",
                "Re-run syntax check and visible example tests after repair.",
            )
        elif action_key == "regenerate_grounded":
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.MODEL,
                payload["tier"],
                "Diagnosis UNSUPPORTED_CLAIM: regenerate strictly from evidence with citations.",
                params={"grounded_retry": True},
            )
            if self._registry.has_chat("verifier"):
                self._run_node(
                    nodes,
                    results,
                    query,
                    estimate,
                    context,
                    NodeType.VERIFY,
                    "verifier",
                    "Verify regenerated grounded answer.",
                )
        elif action_key.startswith("verify"):
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.VERIFY,
                "verifier",
                "Verification step required by risk/budget or diagnosis.",
            )
        elif action_key.startswith("rerun_calc:"):
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.TOOL,
                "calculator",
                f"Re-evaluate calculator expression using escalated tier '{payload['tier']}'.",
                params={"adopt_calc": False, "expr_model": payload["tier"]},
            )
        elif action_key.startswith("escalate:"):
            tier = payload["tier"]
            self._run_node(
                nodes,
                results,
                query,
                estimate,
                context,
                NodeType.MODEL,
                tier,
                f"Escalate to stronger model tier '{tier}'.",
            )
            if estimate.task_type == TaskType.CODE or payload.get("rerun_code"):
                self._run_node(
                    nodes,
                    results,
                    query,
                    estimate,
                    context,
                    NodeType.TOOL,
                    "code_runner",
                    "Check escalated code against syntax and example tests.",
                )
            elif (
                estimate.task_type == TaskType.MATH
                or (estimate.task_type == TaskType.IMAGE and context.get("image_subtask") == "math")
            ) and payload.get("rerun_calc"):
                self._run_node(
                    nodes,
                    results,
                    query,
                    estimate,
                    context,
                    NodeType.TOOL,
                    "calculator",
                    "Re-run calculator verification after model escalation.",
                )

    def run(self, query: Query) -> Trace:
        """Execute adaptive routing, confidence assessment, and targeted escalation."""
        budget_cfg = self._config.budgets[query.budget.value]
        estimate = self._estimator.estimate(query)
        nodes = build_initial_graph(query, estimate, self._config)
        results: list[NodeResult] = []
        diagnoses: list[Diagnosis] = []
        escalations: list[str] = []
        attempted: set[str] = set()
        context: dict[str, Any] = {}
        has_errors = False

        # Execute initial graph (checking budget before each step after first)
        for idx, node in enumerate(nodes):
            if idx > 0 and self._budget_exceeded(estimate, results, budget_cfg):
                nodes = nodes[:idx]
                break
            res = self._executor.execute_node(node, query, estimate, context)
            results.append(res)
            if not res.success:
                has_errors = True
            if estimate.task_type == TaskType.IMAGE and node.node_type == NodeType.OCR:
                if not res.success or not context.get("ocr_text"):
                    nodes = nodes[: idx + 1]
                    total_lat, total_load, total_infer, total_cost = self._totals(
                        estimate, results
                    )
                    diagnoses.append(
                        Diagnosis(
                            node_id=node.node_id,
                            score=0.0,
                            code=DiagnosisCode.MISSING_FACTS,
                            evidence={"ocr_error": res.error or "Empty OCR output"},
                        )
                    )
                    return Trace(
                        query=query,
                        estimate=estimate,
                        nodes=nodes,
                        results=results,
                        diagnoses=diagnoses,
                        escalations=[],
                        final_answer="",
                        final_confidence=0.0,
                        low_confidence=True,
                        has_errors=True,
                        stop_reason=StopReason.NO_FURTHER_ACTION,
                        total_latency_ms=total_lat,
                        total_load_duration_ms=total_load,
                        total_inference_latency_ms=total_infer,
                        total_cost_units_estimate=total_cost,
                    )
                ocr_low = context["ocr_text"].lower()
                if re.search(r"\d\s*[+*/=]\s*\d|\d\s+-\s+\d", ocr_low) or any(
                    kw in ocr_low
                    for kw in ("calculate", "compute", "sum", "total", "how many", "price")
                ):
                    context["image_subtask"] = "math"

        best_answer = context.get("latest_answer", "")
        best_confidence = 0.0
        stop_reason = StopReason.NO_FURTHER_ACTION
        escalation_steps = 0
        prev_score: float | None = None
        last_action_type: str | None = None

        while True:
            if self._budget_exceeded(estimate, results, budget_cfg):
                if context.get("latest_answer") and results and results[-1].success:
                    best_answer = context["latest_answer"]
                total_lat, _, _, total_cost = self._totals(estimate, results)
                diagnoses.append(
                    Diagnosis(
                        node_id=results[-1].node_id if results else "n0",
                        score=best_confidence,
                        code=DiagnosisCode.BUDGET_EXHAUSTED,
                        evidence={
                            "total_latency_ms": total_lat,
                            "max_latency_ms": budget_cfg.max_latency_ms,
                            "total_cost_units_estimate": total_cost,
                            "max_cost_units": budget_cfg.max_cost_units,
                        },
                    )
                )
                stop_reason = StopReason.BUDGET_EXHAUSTED
                break

            self._ensure_agreement_sample(nodes, results, query, estimate, context, budget_cfg)
            diag = diagnose_state(query, estimate, results, context, self._config)
            diagnoses.append(diag)

            current_answer = context.get("latest_answer", "")
            if current_answer and diag.score >= best_confidence:
                best_answer = current_answer
                best_confidence = diag.score
            elif not best_answer and current_answer:
                best_answer = current_answer
                best_confidence = diag.score

            # High-risk / careful requires verification of the latest candidate before accepting
            needs_verify = (
                (estimate.risk == RiskLevel.HIGH or query.budget.value == "careful")
                and context.get("verified_for_node_id") != context.get("latest_model_node_id")
                and bool(current_answer)
                and self._registry.has_chat("verifier")
                and f"verify:{context.get('latest_model_node_id')}" not in attempted
            )
            if diag.code == DiagnosisCode.OK and needs_verify:
                if escalation_steps >= budget_cfg.max_steps:
                    stop_reason = StopReason.MAX_STEPS
                    break
                if self._budget_exceeded(estimate, results, budget_cfg):
                    stop_reason = StopReason.BUDGET_EXHAUSTED
                    break
                verify_key = f"verify:{context.get('latest_model_node_id')}"
                attempted.add(verify_key)
                escalations.append(verify_key)
                escalation_steps += 1
                self._execute_action(verify_key, {}, nodes, results, query, estimate, context)
                prev_score = diag.score
                last_action_type = "verify"
                continue

            if diag.code == DiagnosisCode.OK and diag.score >= budget_cfg.confidence_threshold:
                stop_reason = StopReason.CONFIDENCE_MET
                break

            # Stop on no improvement after a terminal escalation attempt
            if (
                prev_score is not None
                and diag.score <= prev_score
                and last_action_type
                not in ("repair", "add_calculator", "add_retrieval", "regenerate_grounded")
            ):
                stop_reason = StopReason.NO_IMPROVEMENT
                break

            if escalation_steps >= budget_cfg.max_steps:
                stop_reason = StopReason.MAX_STEPS
                break

            plan = self._plan_action(diag, estimate, context, attempted)
            if plan is None:
                stop_reason = (
                    StopReason.MODEL_ERROR
                    if (has_errors and not best_answer)
                    else StopReason.NO_FURTHER_ACTION
                )
                break

            action_key, payload = plan
            attempted.add(action_key)
            escalations.append(action_key)
            escalation_steps += 1

            before_len = len(results)
            self._execute_action(action_key, payload, nodes, results, query, estimate, context)
            if any(not r.success for r in results[before_len:]):
                has_errors = True

            prev_score = diag.score
            last_action_type = (
                "repair"
                if action_key.startswith("repair:")
                else (
                    "add_calculator"
                    if action_key == "add_calculator"
                    else ("add_retrieval" if action_key == "add_retrieval" else action_key)
                )
            )

        total_lat, total_load, total_infer, total_cost = self._totals(estimate, results)
        final_conf = best_confidence if best_answer else 0.0
        low_conf = (
            stop_reason != StopReason.CONFIDENCE_MET
            or final_conf < budget_cfg.confidence_threshold
            or not bool(best_answer)
        )

        return Trace(
            query=query,
            estimate=estimate,
            nodes=nodes,
            results=results,
            diagnoses=diagnoses,
            escalations=escalations,
            final_answer=best_answer,
            final_confidence=round(final_conf, 4),
            low_confidence=low_conf,
            has_errors=has_errors,
            stop_reason=stop_reason,
            total_latency_ms=total_lat,
            total_load_duration_ms=total_load,
            total_inference_latency_ms=total_infer,
            total_cost_units_estimate=total_cost,
        )
