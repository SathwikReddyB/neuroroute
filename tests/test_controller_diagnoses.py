"""Phase 4 tests: every diagnosis, every stop reason, verifier bounds, and non-repeat."""

from __future__ import annotations

import hashlib
from typing import Sequence

from app.confidence.checks import check_code, check_docs, check_math
from app.core.config import load_config
from app.core.models import (
    BudgetMode,
    DiagnosisCode,
    Query,
    RiskLevel,
    StopReason,
)
from app.models.base import (
    BaseChatModel,
    BaseEmbeddingModel,
    EmbeddingResponse,
    ModelResponse,
)
from app.models.registry import ModelRegistry
from app.router.controller import NeuroRouteController
from app.tools.retrieval import HybridRetriever


class _FakeEmbed(BaseEmbeddingModel):
    model_key = "embeddings"
    model_name = "fake-embed"

    def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        vectors = []
        for text in texts:
            vec = [0.0] * 64
            for tok in text.lower().split():
                idx = int(hashlib.md5(tok.encode()).hexdigest(), 16) % 64
                vec[idx] += 1.0
            vectors.append(vec)
        return EmbeddingResponse(
            model_key=self.model_key,
            model_name=self.model_name,
            embeddings=vectors,
            latency_ms=5.0,
            cost_units_estimate=0.5,
            success=True,
        )


class _ScriptedModel(BaseChatModel):
    """Scripted unit-test model recording every call's temperature/seed."""

    def __init__(self, key: str, fn) -> None:
        self.model_key = key
        self.model_name = f"scripted-{key}"
        self._fn = fn
        self.calls: list[dict] = []

    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float | None = None,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> ModelResponse:
        self.calls.append(
            {"prompt": prompt, "system": system, "temperature": temperature, "seed": seed}
        )
        return self._fn(len(self.calls), prompt, system, temperature, seed)


def _ok_resp(key: str, text: str, tokens: int = 20, latency_ms: float = 20.0) -> ModelResponse:
    return ModelResponse(
        model_key=key,
        model_name=f"scripted-{key}",
        text=text,
        total_tokens=tokens,
        latency_ms=latency_ms,
        inference_latency_ms=latency_ms,
        cost_units_estimate=float(tokens),
        success=True,
    )


def test_deterministic_checks_and_verifier_cannot_override_failures() -> None:
    cfg = load_config().confidence

    # Math without valid expression -> low confidence, NOT passed
    m_no_expr = check_math(
        "n1", "FINAL: 42", calc_result=None, verify_result={"verdict": "PASS"}, cfg=cfg
    )
    assert m_no_expr.code == DiagnosisCode.CALCULATION_ERROR
    assert m_no_expr.score < 0.5

    # Math mismatch even if verifier says PASS -> still CALCULATION_ERROR
    m_mismatch = check_math(
        "n1",
        "FINAL: 99",
        calc_result={"calc_success": True, "calc_value": 42, "expression": "40 + 2"},
        verify_result={"verdict": "PASS"},
        cfg=cfg,
    )
    assert m_mismatch.code == DiagnosisCode.CALCULATION_ERROR
    assert m_mismatch.score < 0.5

    # Code with no example tests -> capped below careful threshold (0.90)
    c_no_tests = check_code(
        "n1",
        "def f(x):\n    return x + 1",
        example_tests=[],
        code_run_result=None,
        verify_result={"verdict": "PASS"},
        cfg=cfg,
        careful_threshold=0.90,
    )
    assert c_no_tests.score < 0.90

    # Code passing example tests + verifier PASS -> code_tests_verified_score
    c_pass_ver = check_code(
        "n1",
        "def f(x):\n    return x + 1",
        example_tests=["assert f(1) == 2"],
        code_run_result=None,
        verify_result={"verdict": "PASS"},
        cfg=cfg,
        careful_threshold=0.90,
    )
    assert c_pass_ver.code == DiagnosisCode.OK
    assert c_pass_ver.score == cfg.code_tests_verified_score

    # Code failing example tests even if verifier PASS -> still CODE_FAILS_CHECKS
    c_fail = check_code(
        "n1",
        "def f(x):\n    return x",
        example_tests=["assert f(1) == 2"],
        code_run_result=None,
        verify_result={"verdict": "PASS"},
        cfg=cfg,
        careful_threshold=0.90,
    )
    assert c_fail.code == DiagnosisCode.CODE_FAILS_CHECKS
    assert c_fail.score < 0.5

    # Docs: "Not found in documents" must never be confident; bad citation lowers confidence
    chunks = [{"source_doc": "01_company_overview.md", "text": "Founded in 2021."}]
    d_not_found = check_docs(
        "n2", "FINAL: Not found in documents.", chunks, None, {"verdict": "PASS"}, cfg
    )
    assert d_not_found.code == DiagnosisCode.MISSING_FACTS
    assert d_not_found.score < 0.5

    d_bad_cit = check_docs(
        "n2",
        "Founded in 2021 [99_fake.md]\nFINAL: 2021",
        chunks,
        None,
        {"verdict": "PASS"},
        cfg,
    )
    assert d_bad_cit.code == DiagnosisCode.UNSUPPORTED_CLAIM
    assert d_bad_cit.score < 0.6


def test_controller_triggers_every_diagnosis_and_stop_reason() -> None:
    cfg = load_config()
    retriever = HybridRetriever(_FakeEmbed())
    retriever.build_index()

    # 1. OK + CONFIDENCE_MET + independent agreement sample (non-zero temp & recorded seed)
    small_ok = _ScriptedModel("small", lambda idx, p, s, t, seed: _ok_resp("small", "FINAL: Mars"))
    reg_ok = ModelRegistry(config=cfg, chat_models={"small": small_ok}, embeddings=_FakeEmbed())
    tr_ok = NeuroRouteController(cfg, reg_ok, retriever).run(
        Query(text="Which planet is the Red Planet?", budget=BudgetMode.BALANCED)
    )
    assert tr_ok.stop_reason == StopReason.CONFIDENCE_MET
    assert any(d.code == DiagnosisCode.OK for d in tr_ok.diagnoses)
    assert len(small_ok.calls) == 2
    assert small_ok.calls[1]["temperature"] == cfg.confidence.agreement_temperature
    assert small_ok.calls[1]["seed"] == cfg.ollama.seed + cfg.confidence.agreement_seed_offset

    # 2. LOW_AGREEMENT -> escalate to medium -> CONFIDENCE_MET
    small_disagree = _ScriptedModel(
        "small",
        lambda idx, p, s, t, seed: _ok_resp("small", "FINAL: A" if idx == 1 else "FINAL: B"),
    )
    med_agree = _ScriptedModel("medium", lambda idx, p, s, t, seed: _ok_resp("medium", "FINAL: Mars"))
    reg_low_agree = ModelRegistry(
        config=cfg,
        chat_models={"small": small_disagree, "medium": med_agree},
        embeddings=_FakeEmbed(),
    )
    tr_agree = NeuroRouteController(cfg, reg_low_agree, retriever).run(
        Query(text="Which planet is the Red Planet?", budget=BudgetMode.BALANCED)
    )
    assert any(d.code == DiagnosisCode.LOW_AGREEMENT for d in tr_agree.diagnoses)
    assert "escalate:medium" in tr_agree.escalations
    assert tr_agree.stop_reason == StopReason.CONFIDENCE_MET

    # 3. MISSING_FACTS -> add_retrieval -> CONFIDENCE_MET
    def _missing_then_grounded(idx, p, s, t, seed):
        if "Context documents:" in p:
            return _ok_resp("small", "Founded in 2021 [01_company_overview.md]\nFINAL: 2021")
        return _ok_resp("small", "FINAL: Not provided in context.")

    small_miss = _ScriptedModel("small", _missing_then_grounded)
    reg_miss = ModelRegistry(config=cfg, chat_models={"small": small_miss}, embeddings=_FakeEmbed())
    tr_miss = NeuroRouteController(cfg, reg_miss, retriever).run(
        Query(text="Tell me the founding year.", budget=BudgetMode.BALANCED)
    )
    assert any(d.code == DiagnosisCode.MISSING_FACTS for d in tr_miss.diagnoses)
    assert "add_retrieval" in tr_miss.escalations

    # 4. CALCULATION_ERROR -> add_calculator -> escalate:medium -> CONFIDENCE_MET
    def _small_calc(idx, p, s, t, seed):
        if "EXPR:" in (s or ""):
            return _ok_resp("small", "EXPR: 120 * 1.4 * 0.85")
        return _ok_resp("small", "FINAL: 150")

    med_math = _ScriptedModel(
        "medium",
        lambda idx, p, s, t, seed: _ok_resp(
            "medium", "EXPR: 120 * 1.4 * 0.85" if "EXPR:" in (s or "") else "FINAL: 142.8"
        ),
    )
    reg_math = ModelRegistry(
        config=cfg,
        chat_models={"small": _ScriptedModel("small", _small_calc), "medium": med_math},
        embeddings=_FakeEmbed(),
    )
    tr_math = NeuroRouteController(cfg, reg_math, retriever).run(
        Query(
            text="A $120 item is marked up 40% then discounted 15%. What is the price?",
            budget=BudgetMode.FAST,
        )
    )
    assert any(d.code == DiagnosisCode.CALCULATION_ERROR for d in tr_math.diagnoses)
    assert "add_calculator" in tr_math.escalations
    assert "escalate:medium" in tr_math.escalations
    assert tr_math.stop_reason == StopReason.CONFIDENCE_MET

    # 5. CODE_FAILS_CHECKS -> repair -> escalate:medium -> NO_IMPROVEMENT (never repeats failed repair!)
    bad_code = "def foo(x):\n    return x"
    small_code = _ScriptedModel("small", lambda idx, p, s, t, seed: _ok_resp("small", bad_code))
    med_code = _ScriptedModel("medium", lambda idx, p, s, t, seed: _ok_resp("medium", bad_code))
    reg_code = ModelRegistry(
        config=cfg,
        chat_models={"small": small_code, "medium": med_code},
        embeddings=_FakeEmbed(),
    )
    tr_code = NeuroRouteController(cfg, reg_code, retriever).run(
        Query(
            text="Write a Python function `foo(x: int) -> int` returning x + 1.",
            example_tests=["assert foo(1) == 2"],
            budget=BudgetMode.BALANCED,
        )
    )
    assert any(d.code == DiagnosisCode.CODE_FAILS_CHECKS for d in tr_code.diagnoses)
    assert tr_code.escalations == ["repair:small", "escalate:medium"]
    assert tr_code.stop_reason == StopReason.NO_IMPROVEMENT
    assert tr_code.low_confidence is True

    # 6. UNSUPPORTED_CLAIM -> regenerate_grounded -> CONFIDENCE_MET
    def _bad_cit_then_good(idx, p, s, t, seed):
        if "unsupported claims" in p.lower():
            return _ok_resp("small", "AES-256-GCM [05_security_and_compliance.md]\nFINAL: AES-256-GCM")
        return _ok_resp("small", "AES-256-GCM [99_fake.md]\nFINAL: AES-256-GCM")

    small_docs = _ScriptedModel("small", _bad_cit_then_good)
    ver_pass = _ScriptedModel("verifier", lambda idx, p, s, t, seed: _ok_resp("verifier", "VERDICT: PASS\nREASON: Grounded."))
    cfg_docs = cfg.model_copy(deep=True)
    cfg_docs.estimator.retrieval_probe.vector_threshold = 0.05
    cfg_docs.estimator.retrieval_probe.bm25_threshold = 0.5
    reg_docs = ModelRegistry(
        config=cfg_docs,
        chat_models={"small": small_docs, "verifier": ver_pass},
        embeddings=_FakeEmbed(),
    )
    tr_docs = NeuroRouteController(cfg_docs, reg_docs, retriever).run(
        Query(
            text="What encryption standard does VelaGrid Systems use for stored telemetry data at rest?",
            budget=BudgetMode.BALANCED,
        )
    )
    assert any(d.code == DiagnosisCode.UNSUPPORTED_CLAIM for d in tr_docs.diagnoses)
    assert "regenerate_grounded" in tr_docs.escalations
    assert tr_docs.stop_reason == StopReason.CONFIDENCE_MET

    # 7. BUDGET_EXHAUSTED
    cfg_tight = cfg.model_copy(deep=True)
    cfg_tight.budgets["fast"].max_cost_units = 10.0
    small_costly = _ScriptedModel("small", lambda idx, p, s, t, seed: _ok_resp("small", "FINAL: 4", tokens=50))
    reg_budget = ModelRegistry(config=cfg_tight, chat_models={"small": small_costly}, embeddings=_FakeEmbed())
    tr_budget = NeuroRouteController(cfg_tight, reg_budget, retriever).run(
        Query(text="What is the capital of Japan?", budget=BudgetMode.FAST)
    )
    assert tr_budget.stop_reason == StopReason.BUDGET_EXHAUSTED
    assert any(d.code == DiagnosisCode.BUDGET_EXHAUSTED for d in tr_budget.diagnoses)
    assert tr_budget.low_confidence is True

    # 8. MAX_STEPS (1 step limit reached during high-risk verification / escalation)
    cfg_steps = cfg.model_copy(deep=True)
    cfg_steps.budgets["balanced"].max_steps = 1
    small_disagree_steps = _ScriptedModel(
        "small",
        lambda idx, p, s, t, seed: _ok_resp("small", "FINAL: X" if idx == 1 else "FINAL: Y"),
    )
    med_still_bad = _ScriptedModel("medium", lambda idx, p, s, t, seed: _ok_resp("medium", "FINAL: Z"))
    reg_steps = ModelRegistry(
        config=cfg_steps,
        chat_models={"small": small_disagree_steps, "medium": med_still_bad},
        embeddings=_FakeEmbed(),
    )
    # Trigger repair -> max_steps=1 hit before escalate:medium
    small_bad_code = _ScriptedModel("small", lambda idx, p, s, t, seed: _ok_resp("small", bad_code))
    reg_steps_code = ModelRegistry(
        config=cfg_steps,
        chat_models={"small": small_bad_code, "medium": med_code},
        embeddings=_FakeEmbed(),
    )
    tr_steps = NeuroRouteController(cfg_steps, reg_steps_code, retriever).run(
        Query(
            text="Write a Python function `foo(x: int) -> int`.",
            example_tests=["assert foo(1) == 2"],
            budget=BudgetMode.BALANCED,
        )
    )
    assert tr_steps.stop_reason == StopReason.MAX_STEPS

    # 9. NO_FURTHER_ACTION (code with no example tests on careful budget -> verified, still < 0.90, no stronger model)
    small_no_test = _ScriptedModel("small", lambda idx, p, s, t, seed: _ok_resp("small", "def g(x):\n    return x"))
    reg_nfa = ModelRegistry(
        config=cfg,
        chat_models={"small": small_no_test, "verifier": ver_pass},
        embeddings=_FakeEmbed(),
    )
    tr_nfa = NeuroRouteController(cfg, reg_nfa, retriever).run(
        Query(text="Write a Python function `g(x: int) -> int`.", budget=BudgetMode.CAREFUL)
    )
    assert tr_nfa.stop_reason == StopReason.NO_FURTHER_ACTION
    assert tr_nfa.low_confidence is True

    # 10. MODEL_ERROR diagnosis and MODEL_ERROR stop reason
    def _timeout_resp(idx, p, s, t, seed):
        return ModelResponse(
            model_key="small",
            model_name="scripted-small",
            latency_ms=50.0,
            inference_latency_ms=50.0,
            success=False,
            timed_out=True,
            error="Timeout",
        )

    reg_err = ModelRegistry(
        config=cfg,
        chat_models={"small": _ScriptedModel("small", _timeout_resp)},
        embeddings=_FakeEmbed(),
    )
    tr_err = NeuroRouteController(cfg, reg_err, retriever).run(
        Query(text="What is the capital of Japan?", budget=BudgetMode.FAST)
    )
    assert tr_err.has_errors is True
    assert tr_err.stop_reason == StopReason.MODEL_ERROR
    assert any(d.code == DiagnosisCode.MODEL_ERROR for d in tr_err.diagnoses)
    assert tr_err.low_confidence is True
