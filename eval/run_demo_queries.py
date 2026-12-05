"""Phase 6 demo script: run 3 fresh non-eval queries twice each via FastAPI."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.api.main import create_app
from app.models.registry import build_registry
from eval.baselines import warmup_all_models


DEMO_QUERIES: list[tuple[str, str, str]] = [
    ("easy", "What is the chemical symbol for potassium?", "balanced"),
    (
        "docs",
        "What is the VelaGrid substation overage fee per month on the Growth plan?",
        "balanced",
    ),
    (
        "high-risk",
        "A child weighing 28 kg needs 15 mg/kg/day of a medication split into 3 equal doses. How many mg is each single dose?",
        "balanced",
    ),
]


def run_demo() -> None:
    registry = build_registry()
    warmup_all_models(registry)
    app = create_app(registry=registry)
    client = TestClient(app)

    health = client.get("/health").json()
    print("Health:", health)

    for label, text, budget in DEMO_QUERIES:
        print(f"\n=== Demo [{label}] ===")
        print(f"Query: {text}")
        for run_idx in (1, 2):
            resp = client.post("/query", json={"text": text, "budget": budget})
            resp.raise_for_status()
            payload = resp.json()
            tr = payload["trace"]
            path = " -> ".join(f"{n['node_type']}:{n['target']}" for n in tr["nodes"])
            diags = [(d["node_id"], d["code"], d["score"]) for d in tr["diagnoses"]]
            ans = tr["final_answer"].replace("\n", " ")
            print(
                f"  Run {run_idx}: path=[{path}] | escalations={tr['escalations']} | "
                f"stop={tr['stop_reason']} | conf={tr['final_confidence']} | "
                f"low_conf={tr['low_confidence']} | total={tr['total_latency_ms']}ms "
                f"(infer={tr['total_inference_latency_ms']}ms, load={tr['total_load_duration_ms']}ms) | "
                f"est_cost={tr['total_cost_units_estimate']}"
            )
            print(f"    diagnoses={diags}")
            print(f"    answer={ans!r}")


if __name__ == "__main__":
    run_demo()
