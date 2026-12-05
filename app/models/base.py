"""Base interfaces and typed responses for model wrappers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Sequence

from pydantic import BaseModel, Field


class ModelResponse(BaseModel):
    """Normalized output, token usage, and timing from a chat model call."""

    model_key: str
    model_name: str
    text: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    latency_ms: float = 0.0
    load_duration_ms: float = 0.0
    inference_latency_ms: float = 0.0
    cost_units_estimate: float = 0.0
    success: bool = True
    timed_out: bool = False
    error: str | None = None


class EmbeddingResponse(BaseModel):
    """Normalized output and timing from an embedding model call."""

    model_key: str
    model_name: str
    embeddings: list[list[float]] = Field(default_factory=list)
    prompt_tokens: int = 0
    latency_ms: float = 0.0
    load_duration_ms: float = 0.0
    inference_latency_ms: float = 0.0
    cost_units_estimate: float = 0.0
    success: bool = True
    timed_out: bool = False
    error: str | None = None


class BaseChatModel(ABC):
    """Abstract chat model client."""

    model_key: str
    model_name: str

    @abstractmethod
    def generate(
        self,
        prompt: str,
        *,
        system: str | None = None,
        temperature: float | None = None,
        seed: int | None = None,
        max_tokens: int | None = None,
    ) -> ModelResponse:
        """Run a single non-streaming completion and return a ModelResponse."""

    def warmup(self) -> ModelResponse:
        """Load the model into memory before timed runs."""
        return self.generate("Reply with OK.", max_tokens=8)


class BaseEmbeddingModel(ABC):
    """Abstract embedding model client."""

    model_key: str
    model_name: str

    @abstractmethod
    def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        """Generate vector embeddings for one or more texts."""

    def warmup(self) -> EmbeddingResponse:
        """Load the embedding model into memory before timed runs."""
        return self.embed(["warmup"])
