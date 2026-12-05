"""Graph node executor recording outputs, tokens, latency, cost, and errors."""

from __future__ import annotations

import re
import time
from typing import Any

from app.core.models import (
    Estimate,
    Node,
    NodeResult,
    NodeType,
    Query,
    StopReason,
    TaskType,
    Trace,
)
from app.models.registry import ModelRegistry
from app.tools.calculator import evaluate_expression
from app.tools.code_runner import extract_code_block, run_python_code
from app.tools.retrieval import HybridRetriever


NON_CODE_SYSTEM = (
    "Answer concisely and accurately. Show brief working only if needed, "
    "and ALWAYS end your response on its own final line as:\nFINAL: <answer>"
)
DOCS_SYSTEM = (
    "Answer strictly using the provided context documents. Cite the source filename(s) "
    "in brackets like [02_pricing_and_plans.md], and ALWAYS end your response on its own final line as:\nFINAL: <answer>"
)
CODE_SYSTEM = (
    "Provide only valid Python code inside a ```python block implementing the requested function."
)
CALC_EXPR_SYSTEM = (
    "Convert the math problem into ONE valid Python arithmetic expression using only numbers, "
    "+, -, *, /, //, %, **, parentheses, sqrt, round, abs. "
    "Output ONLY one line:\nEXPR: <expression>"
)
VERIFY_SYSTEM = (
    "Verify whether the candidate answer accurately and directly answers the query "
    "(and is supported by the provided context if any). "
    "Reply with two lines:\nVERDICT: PASS or FAIL\nREASON: <one concise sentence>"
)


def _format_chunks(chunks: list[dict[str, Any]]) -> str:
    blocks = []
    for c in chunks:
        blocks.append(f"[{c['source_doc']}]\n{c['text']}")
    return "\n\n---\n\n".join(blocks)


def _extract_expr(text: str) -> str:
    m = re.findall(r"(?im)\bEXPR:\s*(.+)$", text)
    if m:
        return m[-1].strip().strip("`")
    for line in reversed([ln.strip() for ln in text.splitlines() if ln.strip()]):
        return line.strip("`")
    return ""


class GraphExecutor:
    """Executes NeuroRoute Nodes and builds complete execution Traces."""

    def __init__(
        self,
        registry: ModelRegistry,
        retriever: HybridRetriever | None = None,
    ) -> None:
        self._registry = registry
        self._retriever = retriever

    def execute_node(
        self,
        node: Node,
        query: Query,
        estimate: Estimate,
        context: dict[str, Any],
    ) -> NodeResult:
        """Execute a single Node without raising on model/tool errors or timeouts."""
        if node.node_type == NodeType.RETRIEVE:
            return self._run_retrieve(node, query, estimate, context)
        if node.node_type == NodeType.MODEL:
            return self._run_model(node, query, estimate, context)
        if node.node_type == NodeType.TOOL:
            if node.target == "calculator":
                return self._run_calculator(node, query, context)
            if node.target == "code_runner":
                return self._run_code_runner(node, query, context)
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                error=f"Unknown tool target: {node.target}",
            )
        if node.node_type == NodeType.VERIFY:
            return self._run_verify(node, query, context)
        if node.node_type == NodeType.OCR:
            return self._run_ocr(node, query, context)
        return NodeResult(
            node_id=node.node_id,
            node_type=node.node_type,
            target=node.target,
            success=False,
            error=f"Unsupported node type: {node.node_type}",
        )

    def _run_retrieve(
        self,
        node: Node,
        query: Query,
        estimate: Estimate,
        context: dict[str, Any],
    ) -> NodeResult:
        top_k = int(node.params.get("top_k", 3))
        if estimate.probe_ran and estimate.probe_chunks and not node.params.get("force_refresh"):
            context["retrieved_chunks"] = estimate.probe_chunks[:top_k]
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=True,
                output=f"Reused {len(context['retrieved_chunks'])} chunks from estimator probe",
                artifacts={"chunks": context["retrieved_chunks"], "reused_probe": True},
            )

        if self._retriever is None:
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                error="No HybridRetriever configured",
            )

        started = time.perf_counter()
        try:
            res = self._retriever.retrieve(query.text, top_k=top_k)
        except Exception as exc:
            elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                latency_ms=elapsed_ms,
                inference_latency_ms=elapsed_ms,
                error=f"{type(exc).__name__}: {exc}",
            )

        chunks_dicts = [c.model_dump() for c in res.chunks]
        if res.success:
            context["retrieved_chunks"] = chunks_dicts
        return NodeResult(
            node_id=node.node_id,
            node_type=node.node_type,
            target=node.target,
            success=res.success,
            output=f"Retrieved {len(chunks_dicts)} chunks",
            artifacts={"chunks": chunks_dicts, "vector_used": res.vector_used},
            latency_ms=res.latency_ms,
            load_duration_ms=res.load_duration_ms,
            inference_latency_ms=res.inference_latency_ms,
            cost_units_estimate=res.cost_units_estimate,
            error=res.error,
        )

    def _build_model_prompt(
        self,
        node: Node,
        query: Query,
        estimate: Estimate,
        context: dict[str, Any],
    ) -> tuple[str, str]:
        parts: list[str] = []
        if context.get("ocr_text"):
            parts.append(f"Extracted image text (OCR):\n{context['ocr_text']}")

        chunks = context.get("retrieved_chunks") or []
        if chunks:
            parts.append(f"Context documents:\n{_format_chunks(chunks)}")

        if node.params.get("repair_error") and context.get("latest_answer"):
            parts.append(
                f"Previous attempt:\n{context['latest_answer']}\n\n"
                f"It failed checks with:\n{node.params['repair_error']}\n"
                "Fix the code and return the complete corrected Python implementation."
            )

        if node.params.get("grounded_retry"):
            parts.append(
                "IMPORTANT: Your previous draft contained unsupported claims or invalid citations. "
                "Include ONLY facts explicitly verified in the context documents above and cite [source_doc]. "
                "Do not invent numbers or details."
            )

        parts.append(f"Query:\n{query.text}")

        if estimate.task_type == TaskType.CODE:
            if query.example_tests:
                parts.append("Example tests:\n" + "\n".join(query.example_tests))
            return "\n\n".join(parts), CODE_SYSTEM

        parts.append("End your response with one final line:\nFINAL: <answer>")
        system = DOCS_SYSTEM if chunks else NON_CODE_SYSTEM
        return "\n\n".join(parts), system

    def _run_model(
        self,
        node: Node,
        query: Query,
        estimate: Estimate,
        context: dict[str, Any],
    ) -> NodeResult:
        if not self._registry.has_chat(node.target):
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                error=f"Model tier '{node.target}' is not enabled or configured",
            )

        model = self._registry.get_chat(node.target)
        prompt, system = self._build_model_prompt(node, query, estimate, context)
        max_tokens = int(node.params.get("max_tokens", 512))
        temperature = node.params.get("temperature")
        seed = node.params.get("seed")

        resp = model.generate(
            prompt,
            system=system,
            temperature=temperature,
            seed=seed,
            max_tokens=max_tokens,
        )
        if resp.success and resp.text:
            if not node.params.get("sample_only"):
                context["latest_answer"] = resp.text
                context["latest_model_tier"] = node.target
                context["latest_model_node_id"] = node.node_id
                context["verified_for_node_id"] = None
                if estimate.task_type == TaskType.MATH or (
                    estimate.task_type == TaskType.IMAGE
                    and context.get("image_subtask") == "math"
                ):
                    context["latest_math_model_output"] = resp.text
            else:
                context["agreement_sample_output"] = resp.text
                context["agreement_sample_node_id"] = node.node_id

        return NodeResult(
            node_id=node.node_id,
            node_type=node.node_type,
            target=node.target,
            success=resp.success,
            timed_out=resp.timed_out,
            output=resp.text,
            artifacts={"model_name": resp.model_name},
            prompt_tokens=resp.prompt_tokens,
            completion_tokens=resp.completion_tokens,
            total_tokens=resp.total_tokens,
            latency_ms=resp.latency_ms,
            load_duration_ms=resp.load_duration_ms,
            inference_latency_ms=resp.inference_latency_ms,
            cost_units_estimate=resp.cost_units_estimate,
            error=resp.error,
        )

    def _run_calculator(
        self,
        node: Node,
        query: Query,
        context: dict[str, Any],
    ) -> NodeResult:
        tier = node.params.get("expr_model") or context.get("latest_model_tier") or "small"
        if not self._registry.has_chat(tier):
            tier = "small"
        if not self._registry.has_chat(tier):
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                error="No model available to extract arithmetic expression",
            )

        model = self._registry.get_chat(tier)
        prompt_parts = []
        if context.get("ocr_text"):
            prompt_parts.append(f"Extracted image text (OCR):\n{context['ocr_text']}")
        if context.get("retrieved_chunks"):
            prompt_parts.append("Context:\n" + _format_chunks(context["retrieved_chunks"]))
        prompt_parts.append(f"Problem:\n{query.text}")
        resp = model.generate(
            "\n\n".join(prompt_parts),
            system=CALC_EXPR_SYSTEM,
            max_tokens=128,
        )
        if not resp.success:
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                timed_out=resp.timed_out,
                prompt_tokens=resp.prompt_tokens,
                completion_tokens=resp.completion_tokens,
                total_tokens=resp.total_tokens,
                latency_ms=resp.latency_ms,
                load_duration_ms=resp.load_duration_ms,
                inference_latency_ms=resp.inference_latency_ms,
                cost_units_estimate=resp.cost_units_estimate,
                error=resp.error,
            )

        expr = _extract_expr(resp.text)
        calc_res = evaluate_expression(expr)
        artifacts = {
            "expression": expr,
            "calc_success": calc_res.success,
            "calc_value": calc_res.value,
            "calc_formatted": calc_res.formatted,
            "calc_error": calc_res.error,
        }
        context["calc_result"] = artifacts

        if calc_res.success:
            final_text = f"Calculated ({expr}) = {calc_res.formatted}\nFINAL: {calc_res.formatted}"
            if node.params.get("adopt_calc", False) or not context.get("latest_answer"):
                context["latest_answer"] = final_text
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=True,
                output=final_text,
                artifacts=artifacts,
                prompt_tokens=resp.prompt_tokens,
                completion_tokens=resp.completion_tokens,
                total_tokens=resp.total_tokens,
                latency_ms=resp.latency_ms,
                load_duration_ms=resp.load_duration_ms,
                inference_latency_ms=resp.inference_latency_ms,
                cost_units_estimate=resp.cost_units_estimate,
            )

        return NodeResult(
            node_id=node.node_id,
            node_type=node.node_type,
            target=node.target,
            success=False,
            output=resp.text,
            artifacts=artifacts,
            prompt_tokens=resp.prompt_tokens,
            completion_tokens=resp.completion_tokens,
            total_tokens=resp.total_tokens,
            latency_ms=resp.latency_ms,
            load_duration_ms=resp.load_duration_ms,
            inference_latency_ms=resp.inference_latency_ms,
            cost_units_estimate=resp.cost_units_estimate,
            error=calc_res.error,
        )

    def _run_code_runner(
        self,
        node: Node,
        query: Query,
        context: dict[str, Any],
    ) -> NodeResult:
        raw_code = context.get("latest_answer", "")
        extracted = extract_code_block(raw_code)
        res = run_python_code(extracted, tests=query.example_tests or None)
        artifacts = {
            "success": res.success,
            "syntax_ok": res.syntax_ok,
            "timed_out": res.timed_out,
            "returncode": res.returncode,
            "stdout": res.stdout,
            "stderr": res.stderr,
            "tests_checked": len(query.example_tests),
        }
        context["code_run_result"] = artifacts
        return NodeResult(
            node_id=node.node_id,
            node_type=node.node_type,
            target=node.target,
            success=res.success,
            timed_out=res.timed_out,
            output=res.stdout or ("Passed" if res.success else (res.error or "Failed")),
            artifacts=artifacts,
            latency_ms=res.latency_ms,
            inference_latency_ms=res.latency_ms,
            error=res.error,
        )

    def _run_verify(
        self,
        node: Node,
        query: Query,
        context: dict[str, Any],
    ) -> NodeResult:
        if not self._registry.has_chat("verifier"):
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                error="Verifier model is not configured",
            )

        candidate = context.get("latest_answer", "")
        if not candidate:
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                error="No candidate answer available to verify",
            )

        parts = [f"Query:\n{query.text}"]
        if context.get("ocr_text"):
            parts.append(f"Extracted image text (OCR):\n{context['ocr_text']}")
        if context.get("retrieved_chunks"):
            parts.append("Evidence:\n" + _format_chunks(context["retrieved_chunks"]))
        parts.append(f"Candidate answer:\n{candidate}")

        resp = self._registry.get_chat("verifier").generate(
            "\n\n".join(parts),
            system=VERIFY_SYSTEM,
            max_tokens=160,
        )
        verdict = "FAIL"
        if resp.success:
            m = re.findall(r"(?im)\bVERDICT:\s*(PASS|FAIL)\b", resp.text)
            if m:
                verdict = m[-1].upper()
        if resp.success:
            context["latest_verify_result"] = {
                "node_id": node.node_id,
                "verdict": verdict,
                "raw": resp.text,
            }
            context["verified_for_node_id"] = context.get("latest_model_node_id")
        return NodeResult(
            node_id=node.node_id,
            node_type=node.node_type,
            target=node.target,
            success=resp.success,
            timed_out=resp.timed_out,
            output=resp.text,
            artifacts={"verdict": verdict},
            prompt_tokens=resp.prompt_tokens,
            completion_tokens=resp.completion_tokens,
            total_tokens=resp.total_tokens,
            latency_ms=resp.latency_ms,
            load_duration_ms=resp.load_duration_ms,
            inference_latency_ms=resp.inference_latency_ms,
            cost_units_estimate=resp.cost_units_estimate,
            error=resp.error,
        )

    def _run_ocr(
        self,
        node: Node,
        query: Query,
        context: dict[str, Any],
    ) -> NodeResult:
        try:
            from app.tools.ocr import extract_text_from_image
        except ImportError:
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                error="OCR tool is scheduled for Phase 7 (app/tools/ocr.py not yet present)",
            )

        if not query.image_path:
            return NodeResult(
                node_id=node.node_id,
                node_type=node.node_type,
                target=node.target,
                success=False,
                error="OCR node executed without image_path",
            )

        ocr_res = extract_text_from_image(query.image_path)
        if ocr_res.success:
            context["ocr_text"] = ocr_res.text
        return NodeResult(
            node_id=node.node_id,
            node_type=node.node_type,
            target=node.target,
            success=ocr_res.success,
            output=ocr_res.text,
            artifacts={
                "readable": ocr_res.readable,
                "mean_confidence": ocr_res.mean_confidence,
            },
            latency_ms=ocr_res.latency_ms,
            inference_latency_ms=ocr_res.latency_ms,
            error=ocr_res.error,
        )

    def execute_graph(
        self,
        query: Query,
        estimate: Estimate,
        nodes: list[Node],
    ) -> Trace:
        """Execute a full planned node sequence (Phase 3 direct execution without escalation)."""
        context: dict[str, Any] = {}
        results: list[NodeResult] = []
        has_errors = False

        for node in nodes:
            res = self.execute_node(node, query, estimate, context)
            results.append(res)
            if not res.success:
                has_errors = True

        total_latency = round(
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

        final_answer = context.get("latest_answer", "")
        stop_reason = (
            StopReason.MODEL_ERROR
            if (has_errors and not final_answer)
            else StopReason.NO_FURTHER_ACTION
        )

        return Trace(
            query=query,
            estimate=estimate,
            nodes=nodes,
            results=results,
            final_answer=final_answer,
            final_confidence=0.0,
            low_confidence=has_errors or not bool(final_answer),
            has_errors=has_errors,
            stop_reason=stop_reason,
            total_latency_ms=total_latency,
            total_load_duration_ms=total_load,
            total_inference_latency_ms=total_infer,
            total_cost_units_estimate=total_cost,
        )
