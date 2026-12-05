"""Task-specific confidence checks (math dual-calc, code tests, docs grounding, agreement)."""

from __future__ import annotations

import math
import re
from fractions import Fraction
from typing import Any

from app.core.config import ConfidenceConfig
from app.core.models import Diagnosis, DiagnosisCode
from app.tools.code_runner import extract_code_block, run_python_code


_NUMBER_RE = re.compile(
    r"(?<![a-zA-Z0-9_-])[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:/\d+)?%?"
)
_CITATION_RE = re.compile(r"\[([a-zA-Z0-9_.-]+\.md)\]")
_TECH_TOKEN_RE = re.compile(r"\b(?:v\d+\.\d+(?:\.\d+)*|[a-zA-Z]+-\d+(?:-[a-zA-Z0-9]+)*|[a-z]+-[a-z]+-[a-z]+)\b")
_REFUSAL_PATTERNS = (
    "not found in",
    "not provided in",
    "not mentioned in",
    "cannot determine",
    "cannot be determined",
    "do not have access",
    "don't have access",
    "no information",
    "not enough information",
    "<answer>",
)


def extract_final_line(text: str) -> str:
    """Return the last 'FINAL: <answer>' payload if present, else stripped text."""
    if not text:
        return ""
    matches = re.findall(r"(?im)\bFINAL:\s*(.+)$", text)
    for candidate in reversed(matches):
        cleaned = candidate.strip().strip("`").strip()
        if cleaned.startswith("**") and cleaned.endswith("**") and len(cleaned) > 4:
            cleaned = cleaned[2:-2].strip()
        if cleaned:
            return cleaned
    return text.strip()


def _unwrap_latex(text: str) -> str:
    out = re.sub(r"\\(?:d?frac)\{([^{}]+)\}\{([^{}]+)\}", r"\1/\2", text)
    return out.replace(r"\(", "").replace(r"\)", "").replace(r"\[", "").replace(r"\]", "")


def _parse_num(token: str) -> float | None:
    cleaned = token.strip().replace(",", "").rstrip("%")
    if not cleaned:
        return None
    try:
        if "/" in cleaned:
            return float(Fraction(cleaned))
        return float(cleaned)
    except (ValueError, ZeroDivisionError):
        return None


def extract_math_number(text: str) -> float | None:
    """Extract numeric answer from a math model response."""
    if not text or not text.strip():
        return None
    target = _unwrap_latex(extract_final_line(text))
    for pattern in (
        r"####\s*([^\n]+)",
        r"\\boxed\{([^}]+)\}",
        r"(?:final\s+answer|answer)\s*(?:is|:|=)\s*(.+?)(?=\.(?:\s|$)|[;\n]|$)",
    ):
        matches = re.findall(pattern, target, flags=re.IGNORECASE)
        if matches:
            nums = _NUMBER_RE.findall(matches[-1])
            if nums:
                val = _parse_num(nums[-1])
                if val is not None:
                    return val
    all_nums = _NUMBER_RE.findall(target)
    for tok in reversed(all_nums):
        val = _parse_num(tok)
        if val is not None:
            return val
    return None


def _is_refusal(text: str) -> bool:
    low = extract_final_line(text).lower()
    full_low = text.lower()
    if not low:
        return True
    return any(pat in low or pat in full_low for pat in _REFUSAL_PATTERNS)


def _verifier_passed(verify_result: dict[str, Any] | None) -> bool | None:
    if not verify_result:
        return None
    return verify_result.get("verdict") == "PASS"


def check_math(
    node_id: str,
    model_output: str,
    calc_result: dict[str, Any] | None,
    verify_result: dict[str, Any] | None,
    cfg: ConfidenceConfig,
) -> Diagnosis:
    """Verify math answer against a separately generated calculator expression."""
    if not model_output or not model_output.strip():
        return Diagnosis(
            node_id=node_id,
            score=0.0,
            code=DiagnosisCode.MODEL_ERROR,
            evidence={"reason": "Empty math model output"},
            recommended_action="escalate_model",
        )

    model_num = extract_math_number(model_output)
    if not calc_result or not calc_result.get("calc_success"):
        action = "add_calculator" if calc_result is None else "escalate_model"
        return Diagnosis(
            node_id=node_id,
            score=cfg.math_no_expr_score,
            code=DiagnosisCode.CALCULATION_ERROR,
            evidence={
                "reason": "No valid calculator expression produced",
                "model_value": model_num,
                "calc_error": calc_result.get("calc_error") if calc_result else "not_run",
            },
            recommended_action=action,
        )

    calc_val = calc_result.get("calc_value")
    if model_num is None or calc_val is None or math.isnan(model_num):
        return Diagnosis(
            node_id=node_id,
            score=cfg.math_mismatch_score,
            code=DiagnosisCode.CALCULATION_ERROR,
            evidence={
                "model_value": model_num,
                "calc_value": calc_val,
                "expression": calc_result.get("expression"),
            },
            recommended_action="escalate_model",
        )

    tol = max(1e-4, 1e-4 * abs(float(calc_val)))
    if abs(model_num - float(calc_val)) > tol:
        return Diagnosis(
            node_id=node_id,
            score=cfg.math_mismatch_score,
            code=DiagnosisCode.CALCULATION_ERROR,
            evidence={
                "model_value": model_num,
                "calc_value": calc_val,
                "expression": calc_result.get("expression"),
            },
            recommended_action="escalate_model",
        )

    verdict = _verifier_passed(verify_result)
    if verdict is False:
        return Diagnosis(
            node_id=node_id,
            score=min(cfg.verifier_fail_cap, cfg.math_match_score),
            code=DiagnosisCode.LOW_AGREEMENT,
            evidence={
                "model_value": model_num,
                "calc_value": calc_val,
                "verifier_verdict": "FAIL",
            },
            recommended_action="escalate_model",
        )

    score = cfg.math_verified_score if verdict is True else cfg.math_match_score
    return Diagnosis(
        node_id=node_id,
        score=score,
        code=DiagnosisCode.OK,
        evidence={
            "model_value": model_num,
            "calc_value": calc_val,
            "expression": calc_result.get("expression"),
            "verifier_verdict": verify_result.get("verdict") if verify_result else None,
        },
    )


def check_code(
    node_id: str,
    code_text: str,
    example_tests: list[str],
    code_run_result: dict[str, Any] | None,
    verify_result: dict[str, Any] | None,
    cfg: ConfidenceConfig,
    careful_threshold: float,
) -> Diagnosis:
    """Verify code via syntax check plus visible example tests only."""
    extracted = extract_code_block(code_text)
    if not extracted:
        return Diagnosis(
            node_id=node_id,
            score=0.0,
            code=DiagnosisCode.MODEL_ERROR,
            evidence={"reason": "Empty code output"},
            recommended_action="escalate_model",
        )

    run_info = code_run_result
    if run_info is None:
        res = run_python_code(extracted, tests=example_tests or None)
        run_info = {
            "success": res.success,
            "syntax_ok": res.syntax_ok,
            "timed_out": res.timed_out,
            "error": res.error,
            "stderr": res.stderr,
            "tests_checked": len(example_tests),
        }

    if not run_info.get("syntax_ok") or not run_info.get("success", False):
        return Diagnosis(
            node_id=node_id,
            score=cfg.code_fail_score,
            code=DiagnosisCode.CODE_FAILS_CHECKS,
            evidence={
                "syntax_ok": run_info.get("syntax_ok"),
                "timed_out": run_info.get("timed_out"),
                "error": run_info.get("error") or run_info.get("stderr"),
                "tests_checked": len(example_tests),
            },
            recommended_action="repair_with_error",
        )

    verdict = _verifier_passed(verify_result)
    if verdict is False:
        return Diagnosis(
            node_id=node_id,
            score=min(cfg.verifier_fail_cap, cfg.code_tests_pass_score),
            code=DiagnosisCode.CODE_FAILS_CHECKS,
            evidence={"tests_checked": len(example_tests), "verifier_verdict": "FAIL"},
            recommended_action="escalate_model",
        )

    if not example_tests:
        capped = min(cfg.code_no_tests_cap, round(careful_threshold - 0.05, 2))
        return Diagnosis(
            node_id=node_id,
            score=capped,
            code=DiagnosisCode.OK,
            evidence={
                "syntax_ok": True,
                "tests_checked": 0,
                "capped_no_example_tests": True,
                "verifier_verdict": verify_result.get("verdict") if verify_result else None,
            },
            recommended_action=None if verify_result is not None else "verify",
        )

    score = cfg.code_tests_verified_score if verdict is True else cfg.code_tests_pass_score
    return Diagnosis(
        node_id=node_id,
        score=score,
        code=DiagnosisCode.OK,
        evidence={
            "syntax_ok": True,
            "tests_checked": len(example_tests),
            "verifier_verdict": verify_result.get("verdict") if verify_result else None,
        },
    )


def _normalize_for_grounding(text: str) -> str:
    cleaned = _unwrap_latex(text).lower().replace("$", "")
    cleaned = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", cleaned)
    return cleaned


def check_docs(
    node_id: str,
    answer_text: str,
    retrieved_chunks: list[dict[str, Any]],
    calc_result: dict[str, Any] | None,
    verify_result: dict[str, Any] | None,
    cfg: ConfidenceConfig,
    query_text: str = "",
) -> Diagnosis:
    """Verify docs answer has retrieved support, valid citations, and grounded claims."""
    if not retrieved_chunks:
        return Diagnosis(
            node_id=node_id,
            score=cfg.docs_missing_facts_score,
            code=DiagnosisCode.MISSING_FACTS,
            evidence={"reason": "No retrieved chunks available"},
            recommended_action="add_retrieval",
        )

    if not answer_text.strip() or _is_refusal(answer_text):
        return Diagnosis(
            node_id=node_id,
            score=cfg.docs_missing_facts_score,
            code=DiagnosisCode.MISSING_FACTS,
            evidence={"refusal_detected": True},
            recommended_action="expand_retrieval",
        )

    retrieved_docs = {c["source_doc"] for c in retrieved_chunks}
    combined_chunks_norm = _normalize_for_grounding(
        "\n".join(c["text"] for c in retrieved_chunks) + "\n" + query_text
    )

    citations = _CITATION_RE.findall(answer_text)
    bad_citations = [cit for cit in citations if cit not in retrieved_docs]

    final_line = extract_final_line(answer_text)
    final_norm = _normalize_for_grounding(final_line)
    calc_val_str = (
        str(calc_result.get("calc_formatted", "")).lower()
        if calc_result and calc_result.get("calc_success")
        else ""
    )

    ungrounded_tokens: list[str] = []
    for num_tok in _NUMBER_RE.findall(final_norm):
        clean_num = num_tok.strip("%")
        if calc_val_str and clean_num == calc_val_str.strip("%"):
            continue
        if not re.search(rf"(?<!\d){re.escape(clean_num)}(?!\d)", combined_chunks_norm):
            ungrounded_tokens.append(num_tok)

    for tech_tok in _TECH_TOKEN_RE.findall(final_line):
        if tech_tok.lower() not in combined_chunks_norm:
            ungrounded_tokens.append(tech_tok)

    if bad_citations or ungrounded_tokens:
        return Diagnosis(
            node_id=node_id,
            score=cfg.docs_unsupported_score,
            code=DiagnosisCode.UNSUPPORTED_CLAIM,
            evidence={
                "bad_citations": bad_citations,
                "ungrounded_tokens": ungrounded_tokens,
                "citations_found": citations,
            },
            recommended_action="regenerate_grounded",
        )

    verdict = _verifier_passed(verify_result)
    if verdict is False:
        return Diagnosis(
            node_id=node_id,
            score=min(cfg.verifier_fail_cap, cfg.docs_grounded_score),
            code=DiagnosisCode.UNSUPPORTED_CLAIM,
            evidence={
                "citations_found": citations,
                "verifier_verdict": "FAIL",
            },
            recommended_action="regenerate_grounded",
        )

    if not citations:
        base_score = cfg.docs_uncited_score
    else:
        base_score = cfg.docs_grounded_score
    score = cfg.docs_verified_score if verdict is True else base_score

    return Diagnosis(
        node_id=node_id,
        score=score,
        code=DiagnosisCode.OK,
        evidence={
            "citations_found": citations,
            "retrieved_docs": sorted(retrieved_docs),
            "verifier_verdict": verify_result.get("verdict") if verify_result else None,
        },
    )


def _normalize_agreement_answer(text: str) -> str:
    final = _unwrap_latex(extract_final_line(text)).lower().strip()
    final = final.replace("$", "")
    final = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", final)
    final = re.sub(r"\s+", " ", final).strip(" .,:;")
    return final


def check_agreement(
    node_id: str,
    primary_answer: str,
    second_answer: str | None,
    verify_result: dict[str, Any] | None,
    cfg: ConfidenceConfig,
) -> Diagnosis:
    """Compare primary deterministic answer against an independent second sample."""
    if not primary_answer or not primary_answer.strip():
        return Diagnosis(
            node_id=node_id,
            score=0.0,
            code=DiagnosisCode.MODEL_ERROR,
            evidence={"reason": "Empty primary answer"},
            recommended_action="escalate_model",
        )

    if _is_refusal(primary_answer):
        return Diagnosis(
            node_id=node_id,
            score=cfg.docs_missing_facts_score,
            code=DiagnosisCode.MISSING_FACTS,
            evidence={"refusal_detected": True},
            recommended_action="add_retrieval",
        )

    if not second_answer or not second_answer.strip():
        return Diagnosis(
            node_id=node_id,
            score=cfg.agreement_fail_score,
            code=DiagnosisCode.LOW_AGREEMENT,
            evidence={"reason": "Independent second sample unavailable or empty"},
            recommended_action="escalate_model",
        )

    n1 = _normalize_agreement_answer(primary_answer)
    n2 = _normalize_agreement_answer(second_answer)
    agree = bool(n1 and n2 and (n1 == n2 or n1 in n2 or n2 in n1))

    if not agree:
        return Diagnosis(
            node_id=node_id,
            score=cfg.agreement_fail_score,
            code=DiagnosisCode.LOW_AGREEMENT,
            evidence={"sample_1": n1, "sample_2": n2, "agreed": False},
            recommended_action="escalate_model",
        )

    verdict = _verifier_passed(verify_result)
    if verdict is False:
        return Diagnosis(
            node_id=node_id,
            score=min(cfg.verifier_fail_cap, cfg.agreement_pass_score),
            code=DiagnosisCode.LOW_AGREEMENT,
            evidence={"sample_1": n1, "sample_2": n2, "agreed": True, "verifier_verdict": "FAIL"},
            recommended_action="escalate_model",
        )

    score = cfg.agreement_verified_score if verdict is True else cfg.agreement_pass_score
    return Diagnosis(
        node_id=node_id,
        score=score,
        code=DiagnosisCode.OK,
        evidence={
            "sample_1": n1,
            "sample_2": n2,
            "agreed": True,
            "verifier_verdict": verify_result.get("verdict") if verify_result else None,
        },
    )
