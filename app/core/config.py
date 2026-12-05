"""Configuration loading for NeuroRoute."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = PROJECT_ROOT / "config.yaml"


class OllamaConfig(BaseModel):
    """Global Ollama server settings."""

    base_url: str = "http://127.0.0.1:11434"
    keep_alive: str = "5m"
    seed: int = 42


class ModelConfig(BaseModel):
    """Configuration for a single model tier or embedding model."""

    name: str | None = None
    provider: Literal["ollama", "openai_compat"] = "ollama"
    enabled: bool = True
    base_url: str | None = None
    cost_weight: float = Field(default=1.0, ge=0.0)
    timeout_s: float = Field(default=30.0, gt=0.0)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    seed: int | None = 42


class BudgetConfig(BaseModel):
    """Limits and thresholds for a budget mode."""

    max_latency_ms: float = Field(gt=0.0)
    max_cost_units: float = Field(gt=0.0)
    confidence_threshold: float = Field(ge=0.0, le=1.0)
    max_steps: int = Field(default=4, ge=1)


class RetrievalProbeConfig(BaseModel):
    """Thresholds for the corpus relevance probe used to detect docs queries."""

    enabled: bool = True
    top_k: int = Field(default=3, ge=1)
    vector_threshold: float = 0.68
    bm25_threshold: float = 5.0
    mid_vector_threshold: float = 0.59
    high_bm25_threshold: float = 10.0
    bm25_only_threshold: float = 10.5


class DifficultyThresholds(BaseModel):
    """Difficulty cutoff thresholds."""

    easy_max: float = 0.35
    hard_min: float = 0.65


class EstimatorConfig(BaseModel):
    """Rule-based estimator keywords and thresholds loaded from config.yaml."""

    code_keywords: list[str] = Field(default_factory=list)
    math_keywords: list[str] = Field(default_factory=list)
    high_risk_keywords: list[str] = Field(default_factory=list)
    hard_keywords: list[str] = Field(default_factory=list)
    retrieval_probe: RetrievalProbeConfig = Field(default_factory=RetrievalProbeConfig)
    difficulty: DifficultyThresholds = Field(default_factory=DifficultyThresholds)


class ConfidenceConfig(BaseModel):
    """Confidence scoring and agreement thresholds loaded from config.yaml."""

    agreement_temperature: float = 0.7
    agreement_seed_offset: int = 1
    agreement_pass_score: float = 0.86
    agreement_verified_score: float = 0.94
    agreement_fail_score: float = 0.35
    math_match_score: float = 0.92
    math_verified_score: float = 0.96
    math_mismatch_score: float = 0.20
    math_no_expr_score: float = 0.25
    code_tests_pass_score: float = 0.90
    code_tests_verified_score: float = 0.95
    code_no_tests_cap: float = 0.78
    code_fail_score: float = 0.20
    docs_grounded_score: float = 0.88
    docs_uncited_score: float = 0.83
    docs_verified_score: float = 0.94
    docs_unsupported_score: float = 0.40
    docs_missing_facts_score: float = 0.20
    verifier_fail_cap: float = 0.55


class StorageConfig(BaseModel):
    """Persistence settings."""

    sqlite_path: str = "traces.db"


class AppConfig(BaseModel):
    """Top-level NeuroRoute configuration."""

    ollama: OllamaConfig = Field(default_factory=OllamaConfig)
    models: dict[str, ModelConfig]
    budgets: dict[str, BudgetConfig]
    escalation_orders: dict[str, list[str]] = Field(
        default_factory=lambda: {
            "math": ["small", "medium", "strong"],
            "docs": ["small", "medium", "strong"],
            "code": ["small", "medium", "strong"],
            "chat": ["small", "medium", "strong"],
            "image": ["small", "medium", "strong"],
        }
    )
    storage: StorageConfig = Field(default_factory=StorageConfig)
    estimator: EstimatorConfig = Field(default_factory=EstimatorConfig)
    confidence: ConfidenceConfig = Field(default_factory=ConfidenceConfig)
    strong_api_key: str | None = None

    def get_escalation_order(self, task_type: str) -> list[str]:
        """Return the configured model escalation sequence for a task type."""
        return list(
            self.escalation_orders.get(task_type, ["small", "medium", "strong"])
        )


def estimate_cost_units(model_key: str, total_tokens: int, config: AppConfig) -> float:
    """Estimate relative cost units as model weight * total tokens (not money)."""
    model_cfg = config.models.get(model_key)
    weight = model_cfg.cost_weight if model_cfg is not None else 1.0
    return round(max(0, total_tokens) * weight, 4)


def load_config(config_path: str | Path | None = None) -> AppConfig:
    """Load config.yaml and overlay supported .env overrides."""
    load_dotenv(PROJECT_ROOT / ".env")
    path = Path(config_path) if config_path else DEFAULT_CONFIG_PATH
    with path.open("r", encoding="utf-8") as handle:
        raw = yaml.safe_load(handle) or {}

    ollama_host = os.getenv("OLLAMA_HOST")
    if ollama_host:
        raw.setdefault("ollama", {})["base_url"] = ollama_host

    strong_key = os.getenv("STRONG_MODEL_API_KEY") or None
    strong_url = os.getenv("STRONG_MODEL_BASE_URL") or None
    strong_name = os.getenv("STRONG_MODEL_NAME") or None

    strong_cfg = raw.setdefault("models", {}).setdefault("strong", {})
    if strong_name:
        strong_cfg["name"] = strong_name
    if strong_url:
        strong_cfg["base_url"] = strong_url
    if strong_key and strong_cfg.get("name") and strong_cfg.get("base_url"):
        strong_cfg["enabled"] = True

    raw["strong_api_key"] = strong_key
    return AppConfig.model_validate(raw)
