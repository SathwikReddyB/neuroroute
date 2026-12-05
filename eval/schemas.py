"""Evaluation-only schemas separated from router-visible Query models."""

from __future__ import annotations

from typing import Literal, Union

from pydantic import BaseModel, Field

from app.core.models import BudgetMode, Query, RiskLevel


RequiredTerm = Union[str, list[str]]


class EvalCase(BaseModel):
    """Benchmark record holding gold answers and hidden tests (never visible to router)."""

    query_id: str
    task_type: Literal["math", "docs", "code", "chat"]
    split: Literal["tuning", "test"]
    difficulty: Literal["easy", "medium", "hard"]
    risk: RiskLevel = RiskLevel.LOW
    text: str
    gold_answer: str
    acceptable_answers: list[str] = Field(default_factory=list)
    required_terms: list[RequiredTerm] = Field(default_factory=list)
    example_tests: list[str] = Field(default_factory=list)
    hidden_tests: list[str] = Field(default_factory=list)
    reference_solution: str | None = None
    source_doc: str | None = None
    source_sentence: str | None = None

    def to_query(self, budget: BudgetMode = BudgetMode.BALANCED) -> Query:
        """Build a sanitized Query with zero gold answers, hidden tests, or solutions."""
        return Query(
            query_id=self.query_id,
            text=self.text,
            budget=budget,
            example_tests=list(self.example_tests),
            metadata={},
        )
