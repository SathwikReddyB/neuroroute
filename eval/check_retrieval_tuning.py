"""Phase 2 check: measure BM25 + FAISS retrieval hit@3 on tuning docs queries only."""

from __future__ import annotations

from pathlib import Path

from app.models.registry import build_registry
from app.tools.retrieval import HybridRetriever
from eval.schemas import EvalCase


QUERIES_PATH = Path(__file__).resolve().parent / "queries.jsonl"


def check_tuning_retrieval_hit_at_3() -> int:
    """Evaluate top-3 hybrid retrieval against tuning docs queries (including multi-doc)."""
    cases = [
        EvalCase.model_validate_json(line)
        for line in QUERIES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    tuning_docs = [c for c in cases if c.split == "tuning" and c.task_type == "docs"]
    assert len(tuning_docs) == 10

    registry = build_registry()
    warm = registry.embeddings.warmup()
    print(
        f"Embeddings warmup: model={registry.embeddings.model_name} | "
        f"ok={warm.success} | total={warm.latency_ms}ms | load={warm.load_duration_ms}ms"
    )
    if not warm.success:
        print(f"ERROR: {warm.error}")
        return 1

    retriever = HybridRetriever(embedding_model=registry.embeddings)
    retriever.build_index()

    hits_all = 0
    multi_doc_total = 0
    multi_doc_hits = 0

    print("\n=== Phase 2 Tuning Docs Retrieval Hit@3 ===")
    for case in tuning_docs:
        required_docs = {d.strip() for d in (case.source_doc or "").split("+") if d.strip()}
        res = retriever.retrieve(case.text, top_k=3)
        found_docs = [c.source_doc for c in res.chunks]
        all_found = required_docs.issubset(set(found_docs))
        if all_found:
            hits_all += 1
        if len(required_docs) > 1:
            multi_doc_total += 1
            if all_found:
                multi_doc_hits += 1

        status = "HIT" if all_found else "MISS"
        print(
            f"[{status}] {case.query_id} | required={sorted(required_docs)} | "
            f"top3={found_docs} | vector_used={res.vector_used} | "
            f"latency={res.latency_ms}ms (load={res.load_duration_ms}ms)"
        )

    print(
        f"\nSummary: hit@3={hits_all}/{len(tuning_docs)} ({hits_all / len(tuning_docs):.1%}) | "
        f"multi_doc_hit@3={multi_doc_hits}/{multi_doc_total}"
    )
    return 0 if hits_all == len(tuning_docs) else 1


if __name__ == "__main__":
    raise SystemExit(check_tuning_retrieval_hit_at_3())
