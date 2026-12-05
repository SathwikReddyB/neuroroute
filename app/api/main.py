"""FastAPI server exposing NeuroRoute inference, trace history, and saved benchmarks."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import BaseModel, Field

from app.core.config import AppConfig, PROJECT_ROOT, load_config
from app.core.models import BudgetMode, Query, Trace
from app.core.traces import TraceStore
from app.models.registry import ModelRegistry, build_registry
from app.router.controller import NeuroRouteController
from app.tools.retrieval import HybridRetriever


RESULTS_DIR = PROJECT_ROOT / "eval" / "results"


class QueryRequest(BaseModel):
    """HTTP request payload for POST /query."""

    text: str = Field(min_length=1)
    budget: BudgetMode = BudgetMode.BALANCED
    example_tests: list[str] = Field(default_factory=list)
    image_path: str | None = None


class QueryResponse(BaseModel):
    """HTTP response returning the full Trace plus readable warning/error banners."""

    trace: Trace
    warning: str | None = None
    error_summary: str | None = None


class ServiceState:
    """Mutable container holding lazy/injected NeuroRoute service dependencies."""

    def __init__(
        self,
        config: AppConfig | None = None,
        registry: ModelRegistry | None = None,
        retriever: HybridRetriever | None = None,
        trace_store: TraceStore | None = None,
        results_dir: Path = RESULTS_DIR,
    ) -> None:
        self.config = config or load_config()
        self.registry = registry or build_registry(self.config)
        self.retriever = retriever or HybridRetriever(self.registry.embeddings)
        self.trace_store = trace_store or TraceStore(
            PROJECT_ROOT / self.config.storage.sqlite_path
        )
        self.results_dir = results_dir
        self._index_attempted = retriever is not None
        self.controller = NeuroRouteController(
            self.config, self.registry, retriever=self.retriever
        )

    def ensure_index(self) -> None:
        """Build hybrid index if not yet built or if FAISS was skipped while Ollama was down."""
        if not self._index_attempted or self.retriever._faiss_index is None:
            try:
                self.retriever.build_index()
            except Exception:
                pass
            self._index_attempted = True


def _check_ollama_health(base_url: str) -> tuple[bool, str | None]:
    try:
        with httpx.Client(timeout=2.0) as client:
            resp = client.get(f"{base_url.rstrip('/')}/api/tags")
            resp.raise_for_status()
        return True, None
    except Exception as exc:
        return False, f"Ollama unreachable at {base_url}: {type(exc).__name__}: {exc}"


def _format_trace_messages(trace: Trace) -> tuple[str | None, str | None]:
    errors = [
        f"{r.node_id} ({r.node_type.value}:{r.target}): "
        + ("Timed out" if r.timed_out else (r.error or "Failed"))
        for r in trace.results
        if not r.success and r.error
    ]
    error_summary = "; ".join(errors) if errors else None
    if trace.has_errors and not error_summary:
        error_summary = "One or more execution nodes failed."

    warning = None
    if trace.low_confidence:
        warning = (
            f"Low confidence answer (score={trace.final_confidence:.2f}, "
            f"stop_reason={trace.stop_reason.value}). Verify before acting on this output."
        )
    return warning, error_summary


def create_app(
    config: AppConfig | None = None,
    registry: ModelRegistry | None = None,
    retriever: HybridRetriever | None = None,
    trace_store: TraceStore | None = None,
    results_dir: Path = RESULTS_DIR,
) -> FastAPI:
    """Create and configure the NeuroRoute FastAPI application."""
    state = ServiceState(
        config=config,
        registry=registry,
        retriever=retriever,
        trace_store=trace_store,
        results_dir=results_dir,
    )
    app = FastAPI(title="NeuroRoute API", version="0.6.0")
    app.state.neuro = state

    @app.get("/health")
    def health() -> dict[str, Any]:
        ollama_ok, ollama_err = _check_ollama_health(state.config.ollama.base_url)
        if ollama_ok and state.retriever._faiss_index is None:
            state.ensure_index()
        return {
            "status": "ok" if ollama_ok else "degraded",
            "ollama_reachable": ollama_ok,
            "ollama_error": ollama_err,
            "vector_index_ready": state.retriever._faiss_index is not None,
            "budgets": list(state.config.budgets.keys()),
            "models": list(state.registry.chat_models.keys()),
        }

    @app.post("/query", response_model=QueryResponse)
    def run_query(req: QueryRequest) -> QueryResponse:
        state.ensure_index()
        query = Query(
            text=req.text,
            budget=req.budget,
            example_tests=req.example_tests,
            image_path=req.image_path,
        )
        try:
            trace = state.controller.run(query)
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=f"NeuroRoute execution failed: {type(exc).__name__}: {exc}",
            ) from exc

        state.trace_store.save(trace)
        warning, error_summary = _format_trace_messages(trace)
        return QueryResponse(
            trace=trace,
            warning=warning,
            error_summary=error_summary,
        )

    @app.post("/query/image", response_model=QueryResponse)
    async def run_image_query(
        file: UploadFile = File(...),
        text: str = Form("Read the text from the image and answer or solve it."),
        budget: BudgetMode = Form(BudgetMode.BALANCED),
    ) -> QueryResponse:
        state.ensure_index()
        suffix = Path(file.filename or "upload.png").suffix or ".png"
        raw_bytes = await file.read()
        if not raw_bytes:
            raise HTTPException(status_code=400, detail="Uploaded image file is empty.")

        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                delete=False, prefix="neuroroute_img_", suffix=suffix
            ) as tmp:
                tmp.write(raw_bytes)
                tmp_path = Path(tmp.name)

            query = Query(
                text=text.strip() or "Read the text from the image and answer or solve it.",
                budget=budget,
                image_path=str(tmp_path),
                metadata={"uploaded_filename": file.filename or "upload"},
            )
            trace = state.controller.run(query)
        except Exception as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Image query execution failed: {type(exc).__name__}: {exc}",
            ) from exc
        finally:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink(missing_ok=True)

        state.trace_store.save(trace)
        warning, error_summary = _format_trace_messages(trace)
        return QueryResponse(
            trace=trace,
            warning=warning,
            error_summary=error_summary,
        )

    @app.get("/traces", response_model=list[Trace])
    def list_traces(limit: int = 25) -> list[Trace]:
        return state.trace_store.list_recent(limit=max(1, min(limit, 200)))

    @app.get("/traces/{trace_id}", response_model=Trace)
    def get_trace(trace_id: str) -> Trace:
        trace = state.trace_store.get(trace_id)
        if trace is None:
            raise HTTPException(status_code=404, detail=f"Trace '{trace_id}' not found.")
        return trace

    @app.get("/benchmark")
    def get_benchmark(split: str = "test") -> dict[str, Any]:
        if split not in ("test", "tuning"):
            raise HTTPException(status_code=400, detail="split must be 'test' or 'tuning'.")
        summary_path = state.results_dir / f"{split}_summary.json"
        report_path = state.results_dir / f"{split}_report.md"
        if not summary_path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Saved benchmark results not found at {summary_path}.",
            )
        payload = json.loads(summary_path.read_text(encoding="utf-8"))
        payload["report_markdown"] = (
            report_path.read_text(encoding="utf-8") if report_path.exists() else ""
        )
        return payload

    return app


app = create_app()
