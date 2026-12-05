"""Phase 0 smoke check: warm up and verify every configured model answers with latency logged."""

from __future__ import annotations

import sys

from app.models.registry import build_registry


def run_smoke() -> int:
    """Warm up each model, run a timed check, and log total/load/inference latency."""
    registry = build_registry()
    failures = 0

    print("=== NeuroRoute Phase 0 Model Smoke Check ===")
    for key, model in registry.chat_models.items():
        warm = model.warmup()
        if not warm.success:
            failures += 1
            print(
                f"[{key}] {model.model_name} WARMUP FAILED: {warm.error} "
                f"(latency={warm.latency_ms}ms)"
            )
            continue

        res = model.generate(
            "Respond with one concise sentence confirming you are ready.",
            max_tokens=32,
        )
        status = "OK" if res.success and bool(res.text) else "FAIL"
        if status != "OK":
            failures += 1
        print(
            f"[{key}] {res.model_name} | status={status} | "
            f"total={res.latency_ms}ms | load={res.load_duration_ms}ms | "
            f"infer={res.inference_latency_ms}ms | tokens={res.total_tokens} | "
            f"est_cost_units={res.cost_units_estimate} | reply={res.text!r}"
        )
        if res.error:
            print(f"  error={res.error}")

    emb_warm = registry.embeddings.warmup()
    if not emb_warm.success:
        failures += 1
        print(
            f"[embeddings] {registry.embeddings.model_name} WARMUP FAILED: {emb_warm.error}"
        )
    else:
        emb = registry.embeddings.embed(["NeuroRoute adaptive inference check"])
        dim = len(emb.embeddings[0]) if emb.embeddings else 0
        status = "OK" if emb.success and dim > 0 else "FAIL"
        if status != "OK":
            failures += 1
        print(
            f"[embeddings] {emb.model_name} | status={status} | "
            f"total={emb.latency_ms}ms | load={emb.load_duration_ms}ms | "
            f"infer={emb.inference_latency_ms}ms | dim={dim} | "
            f"est_cost_units={emb.cost_units_estimate}"
        )
        if emb.error:
            print(f"  error={emb.error}")

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(run_smoke())
