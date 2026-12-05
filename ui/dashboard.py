"""Streamlit dashboard for NeuroRoute live execution traces and saved benchmarks."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx
import pandas as pd
import streamlit as st


API_URL = os.getenv("NEUROROUTE_API_URL", "http://127.0.0.1:8000").rstrip("/")
RESULTS_DIR = Path(__file__).resolve().parents[1] / "eval" / "results"

DEMO_PRESETS: dict[str, tuple[str, str]] = {
    "Easy (small model only)": (
        "What is the chemical symbol for potassium?",
        "balanced",
    ),
    "Docs (corpus retrieval)": (
        "What is the VelaGrid substation overage fee per month on the Growth plan?",
        "balanced",
    ),
    "High-risk (calculator + verify)": (
        "A child weighing 28 kg needs 15 mg/kg/day of a medication split into 3 equal doses. How many mg is each single dose?",
        "balanced",
    ),
}


def _fetch_health() -> dict[str, Any]:
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{API_URL}/health")
            resp.raise_for_status()
            return resp.json()
    except Exception as exc:
        return {
            "status": "offline",
            "ollama_reachable": False,
            "ollama_error": f"FastAPI server unreachable at {API_URL}: {exc}",
        }


def _run_live_query(
    text: str,
    budget: str,
    example_tests: list[str],
) -> tuple[dict[str, Any] | None, str | None]:
    payload = {
        "text": text,
        "budget": budget,
        "example_tests": example_tests,
    }
    try:
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(f"{API_URL}/query", json=payload)
            if resp.status_code >= 400:
                detail = resp.json().get("detail", resp.text)
                return None, f"API error ({resp.status_code}): {detail}"
            return resp.json(), None
    except httpx.TimeoutException:
        return None, "Request to NeuroRoute API timed out after 120s."
    except Exception as exc:
        return None, f"Could not reach NeuroRoute API at {API_URL}: {exc}"


def _run_live_image_query(
    file_name: str,
    file_bytes: bytes,
    file_type: str,
    text: str,
    budget: str,
) -> tuple[dict[str, Any] | None, str | None]:
    try:
        with httpx.Client(timeout=120.0) as client:
            resp = client.post(
                f"{API_URL}/query/image",
                data={
                    "text": text or "Read the text from the image and answer or solve it.",
                    "budget": budget,
                },
                files={"file": (file_name, file_bytes, file_type or "image/png")},
            )
            if resp.status_code >= 400:
                detail = resp.json().get("detail", resp.text)
                return None, f"API error ({resp.status_code}): {detail}"
            return resp.json(), None
    except httpx.TimeoutException:
        return None, "Image request to NeuroRoute API timed out after 120s."
    except Exception as exc:
        return None, f"Could not reach NeuroRoute API at {API_URL}: {exc}"


def _load_saved_benchmark(split: str = "test") -> tuple[dict[str, Any] | None, str | None]:
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{API_URL}/benchmark", params={"split": split})
            if resp.status_code == 200:
                return resp.json(), None
    except Exception:
        pass

    summary_path = RESULTS_DIR / f"{split}_summary.json"
    if summary_path.exists():
        data = json.loads(summary_path.read_text(encoding="utf-8"))
        return data, None
    return None, f"Saved benchmark results not found at {summary_path}."


def _load_recent_traces(limit: int = 10) -> list[dict[str, Any]]:
    try:
        with httpx.Client(timeout=3.0) as client:
            resp = client.get(f"{API_URL}/traces", params={"limit": limit})
            if resp.status_code == 200:
                return resp.json()
    except Exception:
        pass
    return []


def _render_trace(resp_payload: dict[str, Any]) -> None:
    trace = resp_payload["trace"]
    warning = resp_payload.get("warning")
    error_summary = resp_payload.get("error_summary")

    if error_summary:
        st.error(f"Execution Error / Timeout: {error_summary}")
    if warning:
        st.warning(warning)

    st.subheader("Final Answer")
    if trace["final_answer"]:
        st.info(trace["final_answer"])
    else:
        st.warning("No answer produced.")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Confidence", f"{trace['final_confidence']:.2f}")
    c2.metric("Stop Reason", trace["stop_reason"])
    c3.metric("Total Latency", f"{trace['total_latency_ms']:.1f} ms")
    c4.metric(
        "Infer Latency (no load)",
        f"{trace['total_inference_latency_ms']:.1f} ms",
    )
    c5.metric(
        "Est. Cost Units",
        f"{trace['total_cost_units_estimate']:.1f}",
        help="Relative token-weight estimate (model_weight * tokens), not money.",
    )
    st.caption(
        "Cost units are relative token-weight estimates, not money. "
        f"Ollama load_duration totaled {trace['total_load_duration_ms']:.1f} ms."
    )

    est = trace["estimate"]
    with st.expander("Complexity Estimator & Probe Details", expanded=True):
        ec1, ec2, ec3, ec4 = st.columns(4)
        ec1.write(f"**Task Type:** `{est['task_type']}`")
        ec2.write(f"**Difficulty:** `{est['difficulty']:.2f}`")
        ec3.write(f"**Risk:** `{est['risk']}`")
        ec4.write(
            f"**Probe:** `{est['probe_latency_ms']:.1f} ms` "
            f"(vec={est['probe_top_vector_score']:.3f}, bm25={est['probe_top_bm25_score']:.2f})"
            if est.get("probe_ran")
            else "**Probe:** skipped"
        )
        for reason in est.get("reasons", []):
            st.write(f"- {reason}")

    st.subheader("Step-by-Step Execution Path")
    diag_by_node: dict[str, list[dict[str, Any]]] = {}
    for d in trace.get("diagnoses", []):
        diag_by_node.setdefault(d["node_id"], []).append(d)

    results_by_node = {r["node_id"]: r for r in trace.get("results", [])}
    escalations = trace.get("escalations", [])
    if escalations:
        st.write("**Escalations triggered:** " + " -> ".join(f"`{e}`" for e in escalations))
    else:
        st.write("**Escalations triggered:** None (initial graph succeeded)")

    for idx, node in enumerate(trace.get("nodes", []), start=1):
        nid = node["node_id"]
        res = results_by_node.get(nid)
        diags = diag_by_node.get(nid, [])
        status = "OK"
        if res is not None and not res["success"]:
            status = "TIMEOUT" if res.get("timed_out") else "ERROR"

        header = (
            f"Step {idx} ({nid}): `{node['node_type']}:{node['target']}` — "
            f"Status: **{status}**"
        )
        if diags:
            last_d = diags[-1]
            header += f" | Diagnosis: `{last_d['code']}` (score={last_d['score']:.2f})"

        with st.expander(header, expanded=(status != "OK" or bool(diags))):
            st.write(f"**Why selected / escalated:** {node['reason']}")
            if res:
                rc1, rc2, rc3, rc4 = st.columns(4)
                rc1.write(f"**Total:** {res['latency_ms']:.1f} ms")
                rc2.write(f"**Load:** {res['load_duration_ms']:.1f} ms")
                rc3.write(f"**Tokens:** {res['total_tokens']}")
                rc4.write(f"**Est. Cost:** {res['cost_units_estimate']:.1f}")
                if res.get("error"):
                    st.error(f"Node error: {res['error']}")
                if res.get("output"):
                    st.code(res["output"], language="text")
                if res.get("artifacts"):
                    st.json(res["artifacts"])
            for d in diags:
                st.write(
                    f"**Confidence Diagnosis ({d['node_id']}):** "
                    f"`{d['code']}` | score=`{d['score']:.2f}` | "
                    f"action=`{d.get('recommended_action')}`"
                )
                if d.get("evidence"):
                    st.json(d["evidence"])


def _render_live_tab() -> None:
    st.header("Live Adaptive Routing")

    health = _fetch_health()
    if health.get("ollama_reachable"):
        st.success(
            f"API & Ollama connected | Vector index ready: {health.get('vector_index_ready')} "
            f"| Models: {', '.join(health.get('models', []))}"
        )
    else:
        st.error(
            health.get("ollama_error")
            or "Ollama or FastAPI server is unreachable. Check `ollama serve` and FastAPI."
        )

    preset_cols = st.columns(len(DEMO_PRESETS))
    for col, (label, (preset_text, preset_budget)) in zip(preset_cols, DEMO_PRESETS.items()):
        if col.button(label, use_container_width=True):
            st.session_state["query_text"] = preset_text
            st.session_state["budget_mode"] = preset_budget

    query_text = st.text_area(
        "Query",
        key="query_text",
        height=100,
        placeholder="Ask a general question, math problem, VelaGrid docs question, or Python coding task...",
    )
    col_budget, col_tests = st.columns([1, 2])
    budget = col_budget.selectbox(
        "Budget Mode",
        options=["fast", "balanced", "careful"],
        index=["fast", "balanced", "careful"].index(
            st.session_state.get("budget_mode", "balanced")
        ),
    )
    tests_raw = col_tests.text_area(
        "Optional Visible Example Tests (one Python assert per line)",
        height=70,
        placeholder="assert fn(2) == 4",
    )

    uploaded_img = st.file_uploader(
        "Optional Image Upload (Tesseract OCR text extraction only — no visual understanding or audio)",
        type=["png", "jpg", "jpeg", "webp", "bmp", "tiff"],
    )
    if uploaded_img is not None:
        st.image(uploaded_img, caption=f"Uploaded: {uploaded_img.name}", width=360)

    if st.button("Run NeuroRoute", type="primary"):
        if uploaded_img is not None:
            with st.spinner("Extracting OCR text and running adaptive graph..."):
                resp_payload, err = _run_live_image_query(
                    uploaded_img.name,
                    uploaded_img.getvalue(),
                    uploaded_img.type or "image/png",
                    query_text.strip(),
                    budget,
                )
            if err:
                st.error(err)
            elif resp_payload is not None:
                st.session_state["last_response"] = resp_payload
        elif not query_text.strip():
            st.warning("Please enter a query or upload an image.")
        else:
            tests = [ln.strip() for ln in tests_raw.splitlines() if ln.strip()]
            with st.spinner("Running adaptive graph..."):
                resp_payload, err = _run_live_query(query_text.strip(), budget, tests)
            if err:
                st.error(err)
            elif resp_payload is not None:
                st.session_state["last_response"] = resp_payload

    if "last_response" in st.session_state:
        _render_trace(st.session_state["last_response"])

    with st.expander("Recent Stored Traces (SQLite)"):
        recent = _load_recent_traces(limit=10)
        if not recent:
            st.write("No traces recorded yet (or API offline).")
        else:
            rows = [
                {
                    "trace_id": t["trace_id"][:8],
                    "task": t["estimate"]["task_type"],
                    "budget": t["query"]["budget"],
                    "conf": round(t["final_confidence"], 2),
                    "stop_reason": t["stop_reason"],
                    "escalations": ", ".join(t["escalations"]) or "none",
                    "total_ms": t["total_latency_ms"],
                    "est_cost": t["total_cost_units_estimate"],
                    "query": t["query"]["text"][:60],
                }
                for t in recent
            ]
            st.dataframe(pd.DataFrame(rows), use_container_width=True)


def _render_benchmark_tab() -> None:
    st.header("Saved Benchmark Results (`test` split, n=60)")
    st.caption(
        "Loaded directly from saved frozen test results (`eval/results/test_summary.json`). "
        "Benchmarks are never rerun from the UI."
    )

    data, err = _load_saved_benchmark("test")
    if err or data is None:
        st.error(err or "No saved benchmark results found.")
        return

    st.info(
        f"Oracle evaluates {len(data['oracle_paths'])} static paths: "
        + ", ".join(f"`{p}`" for p in data["oracle_paths"])
        + ". NeuroRoute can also run dynamic code-repair and grounded-regeneration paths outside this static set. "
        "Cost units are relative token-weight estimates, not money."
    )

    overall_rows = []
    for s in data["summaries"]:
        ci_lo, ci_hi = s["ci_95"]
        overall_rows.append(
            {
                "System": s["system"],
                "Correct": f"{s['correct']}/{s['total']}",
                "Accuracy": f"{s['accuracy']:.1%}",
                "95% Bootstrap CI": f"[{ci_lo:.1%}, {ci_hi:.1%}]",
                "Gap to Oracle": f"{s['gap_to_oracle_pp']:+.1f} pp"
                if s["gap_to_oracle_pp"] is not None
                else "0.0 pp",
                "p50 / p95 Total (ms)": f"{s['latency_total_ms']['p50']:.0f} / {s['latency_total_ms']['p95']:.0f}",
                "p50 / p95 Infer (ms)": f"{s['latency_infer_ms']['p50']:.0f} / {s['latency_infer_ms']['p95']:.0f}",
                "Mean Est. Cost": round(s["cost_units_estimate"]["mean"], 1),
                "Esc. Rate": f"{s['escalation_rate']:.1%}"
                if s["system"] == "neuroroute"
                else "n/a",
            }
        )
    st.subheader("Overall Comparison")
    st.dataframe(pd.DataFrame(overall_rows), use_container_width=True, hide_index=True)

    per_type_rows = []
    for s in data["summaries"]:
        pt = s["per_type"]
        per_type_rows.append(
            {
                "System": s["system"],
                "Math": f"{pt['math']['passed']}/{pt['math']['total']} ({pt['math']['accuracy']:.1%})",
                "Docs": f"{pt['docs']['passed']}/{pt['docs']['total']} ({pt['docs']['accuracy']:.1%})",
                "Code": f"{pt['code']['passed']}/{pt['code']['total']} ({pt['code']['accuracy']:.1%})",
                "Chat": f"{pt['chat']['passed']}/{pt['chat']['total']} ({pt['chat']['accuracy']:.1%})",
            }
        )
    st.subheader("Per-Type Accuracy")
    st.dataframe(pd.DataFrame(per_type_rows), use_container_width=True, hide_index=True)

    st.subheader("Honest Losses & Tradeoffs")
    st.write(
        "- **Wins**: NeuroRoute beats `always-small` (+26.6 pp) and `always-medium` (+21.6 pp), "
        "outperforms `fixed` on `math` (93.3% vs 86.7%), and cuts mean estimated cost by **3.4x** "
        "(1249.7 vs 4250.8) and p50 latency by **2.9x** (4.5s vs 12.8s) relative to `fixed`.\n"
        "- **Losses**: NeuroRoute trails `fixed` / `retrieval+medium` overall by **5.0 pp** (83.3% vs 88.3%), "
        "trailing on `chat` (80.0% vs 93.3% because escalation sent two general queries to the coder 7B model), "
        "`docs` (73.3% vs 80.0%), and `code` (86.7% vs 93.3%).\n"
        f"- **Oracle unsolved queries ({len(data.get('oracle_none_correct', []))})**: "
        f"{', '.join(data.get('oracle_none_correct', []))}"
    )

    col_c1, col_c2 = st.columns(2)
    pareto_img = RESULTS_DIR / "test_pareto.png"
    per_type_img = RESULTS_DIR / "test_per_type.png"
    conf_img = RESULTS_DIR / "test_confidence.png"
    if pareto_img.exists():
        col_c1.image(str(pareto_img), caption="Accuracy vs Cost & Inference Latency")
    if per_type_img.exists():
        col_c2.image(str(per_type_img), caption="Per-Type Accuracy")

    st.subheader("Confidence Calibration & Confident Wrong Answers")
    col_b1, col_b2 = st.columns([1, 1])
    bucket_rows = [
        {
            "Bucket": name,
            "Correct": b["correct"],
            "Total": b["total"],
            "Accuracy": f"{b['accuracy']:.1%}" if b["accuracy"] is not None else "n/a",
        }
        for name, b in data.get("confidence_buckets", {}).items()
    ]
    col_b1.dataframe(pd.DataFrame(bucket_rows), use_container_width=True, hide_index=True)
    if conf_img.exists():
        col_b2.image(str(conf_img), caption="Confidence Calibration")

    wrong_hc = data.get("wrong_high_confidence", [])
    st.write(f"**Wrong Answers Marked High Confidence ({len(wrong_hc)}):**")
    if wrong_hc:
        st.dataframe(pd.DataFrame(wrong_hc), use_container_width=True, hide_index=True)
    else:
        st.write("None.")


def main() -> None:
    st.set_page_config(page_title="NeuroRoute", layout="wide")
    st.title("NeuroRoute — Adaptive Inference Routing")
    tab_live, tab_bench = st.tabs(["Live Query", "Benchmark Comparison"])
    with tab_live:
        _render_live_tab()
    with tab_bench:
        _render_benchmark_tab()


if __name__ == "__main__":
    main()
