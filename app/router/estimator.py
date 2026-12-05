"""Rule-based complexity estimator operating strictly on router-visible Query."""

from __future__ import annotations

import re

from app.core.config import AppConfig
from app.core.models import Estimate, Query, RiskLevel, TaskType
from app.tools.retrieval import HybridRetriever


_NUMBER_RE = re.compile(r"(?<!\w)\d+(?:,\d{3})*(?:\.\d+)?%?")
_DEF_RE = re.compile(r"\bdef\s+[a-zA-Z_]\w*\s*\(")
_TYPE_ARROW_RE = re.compile(r"->\s*(?:int|float|str|bool|list|dict|tuple|None)")
_ARITH_OP_RE = re.compile(r"(?:\d\s*[+*/^=]\s*\d|\d\s+-\s+\d)")


def _contains_keyword(text_lower: str, keyword: str) -> bool:
    kw = keyword.lower()
    if any(ch in kw for ch in " []():->`"):
        return kw in text_lower
    return re.search(rf"(?<!\w){re.escape(kw)}(?!\w)", text_lower) is not None


class ComplexityEstimator:
    """Rules-only estimator predicting task_type, difficulty, risk, and capabilities."""

    def __init__(
        self,
        config: AppConfig,
        retriever: HybridRetriever | None = None,
    ) -> None:
        self._config = config
        self._retriever = retriever

    def estimate(self, query: Query) -> Estimate:
        """Estimate task type, difficulty (0-1), risk, capabilities, and reasons."""
        cfg = self._config.estimator
        text = query.text.strip()
        text_lower = text.lower()
        reasons: list[str] = []
        capabilities: list[str] = []

        probe_ran = False
        probe_latency_ms = 0.0
        probe_load_ms = 0.0
        probe_infer_ms = 0.0
        probe_cost = 0.0
        probe_vec = 0.0
        probe_bm25 = 0.0
        probe_doc: str | None = None
        probe_chunks: list[dict] = []

        num_matches = _NUMBER_RE.findall(text)
        num_count = len(num_matches)
        math_hits = [kw for kw in cfg.math_keywords if _contains_keyword(text_lower, kw)]
        code_hits = [kw for kw in cfg.code_keywords if _contains_keyword(text_lower, kw)]

        # 1. Task type routing (Query-only signals + corpus retrieval probe)
        if query.image_path:
            task_type = TaskType.IMAGE
            capabilities.append("ocr")
            reasons.append("Image path attached; OCR required.")
        elif query.example_tests or code_hits or _DEF_RE.search(text) or _TYPE_ARROW_RE.search(text):
            task_type = TaskType.CODE
            capabilities.append("code_runner")
            if query.example_tests:
                reasons.append(f"Detected {len(query.example_tests)} visible example test(s).")
            if code_hits:
                reasons.append(f"Matched code signal(s): {code_hits[:3]}.")
        else:
            docs_hit = False
            rp = cfg.retrieval_probe
            if self._retriever is not None and rp.enabled:
                probe = self._retriever.retrieve(text, top_k=rp.top_k)
                probe_ran = True
                probe_latency_ms = probe.latency_ms
                probe_load_ms = probe.load_duration_ms
                probe_infer_ms = probe.inference_latency_ms
                probe_cost = probe.cost_units_estimate
                if probe.success and probe.chunks:
                    top = probe.chunks[0]
                    probe_vec = top.vector_score
                    probe_bm25 = top.bm25_score
                    probe_doc = top.source_doc
                    probe_chunks = [c.model_dump() for c in probe.chunks]
                    if probe.vector_used:
                        docs_hit = (
                            (
                                probe_vec >= rp.vector_threshold
                                and probe_bm25 >= rp.bm25_threshold
                            )
                            or (
                                probe_vec >= rp.mid_vector_threshold
                                and probe_bm25 >= rp.high_bm25_threshold
                            )
                        )
                    else:
                        docs_hit = probe_bm25 >= rp.bm25_only_threshold

            if docs_hit:
                task_type = TaskType.DOCS
                capabilities.append("retrieval")
                reasons.append(
                    f"Retrieval probe matched corpus ({probe_doc}: vec={probe_vec:.3f}, bm25={probe_bm25:.2f})."
                )
                if num_count >= 2 and math_hits:
                    capabilities.append("calculator")
                    reasons.append("Docs query includes quantitative calculation signals.")
            else:
                if probe_ran:
                    reasons.append(
                        f"Retrieval probe below threshold (vec={probe_vec:.3f}, bm25={probe_bm25:.2f})."
                    )
                qualitative_choice = "answer '" in text_lower or 'answer "' in text_lower
                has_arith_op = bool(_ARITH_OP_RE.search(text_lower))
                is_math = (
                    not qualitative_choice
                    and (
                        has_arith_op
                        or num_count >= 3
                        or (num_count >= 2 and len(math_hits) >= 1)
                        or (num_count >= 1 and len(math_hits) >= 2)
                    )
                )
                if is_math:
                    task_type = TaskType.MATH
                    capabilities.append("calculator")
                    reasons.append(
                        f"Detected math query (numbers={num_count}, keywords={math_hits[:3]})."
                    )
                else:
                    task_type = TaskType.CHAT
                    reasons.append("No image, code, corpus-doc, or numeric calculation signal; treating as chat/factual.")

        # 2. Risk classification (high risk forces verification)
        risk_hits = [kw for kw in cfg.high_risk_keywords if _contains_keyword(text_lower, kw)]
        if risk_hits:
            risk = RiskLevel.HIGH
            if "verify" not in capabilities:
                capabilities.append("verify")
            reasons.append(f"High-risk indicator(s): {risk_hits[:3]}.")
        else:
            risk = RiskLevel.LOW

        # 3. Difficulty score in [0.0, 1.0]
        score = 0.15
        word_count = len(text.split())
        if word_count > 18:
            score += 0.15
            reasons.append(f"Longer prompt ({word_count} words).")
        if word_count > 32:
            score += 0.10
        if num_count >= 3:
            score += 0.15
            reasons.append(f"High numeric density ({num_count} numbers).")
        if any(
            sep in text_lower
            for sep in (" and then ", " then ", " after ", " before ", " including ", " edge cases")
        ):
            score += 0.15
            reasons.append("Multi-step or edge-case phrasing.")
        hard_hits = [kw for kw in cfg.hard_keywords if _contains_keyword(text_lower, kw)]
        if hard_hits:
            score += 0.25
            reasons.append(f"Hard keyword(s): {hard_hits[:3]}.")
        if task_type in (TaskType.CODE, TaskType.DOCS):
            score += 0.15

        difficulty = round(min(0.98, max(0.05, score)), 2)

        return Estimate(
            task_type=task_type,
            difficulty=difficulty,
            risk=risk,
            capabilities=capabilities,
            reasons=reasons,
            probe_ran=probe_ran,
            probe_latency_ms=probe_latency_ms,
            probe_load_duration_ms=probe_load_ms,
            probe_inference_latency_ms=probe_infer_ms,
            probe_cost_units_estimate=probe_cost,
            probe_top_vector_score=probe_vec,
            probe_top_bm25_score=probe_bm25,
            probe_top_doc=probe_doc,
            probe_chunks=probe_chunks,
        )
