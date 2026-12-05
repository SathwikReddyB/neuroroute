# NeuroRoute

Adaptive inference routing with diagnosis-driven escalation (`Input -> Complexity Estimator -> Model/Tool Graph -> Execution -> Confidence Check -> Escalation/Termination`).

> **Scope note (multimodal):** Image input uses local **Tesseract OCR text extraction only**. True visual understanding (VLMs, scene/object/diagram comprehension) and audio input are not supported in this version.
> **Benchmark provenance:** Saved `test` benchmark results in `eval/results/` come from frozen git tag `phase5-frozen-pre-test` (`e523be2`), **before Phase 7 OCR was added**, and were never overwritten or rerun.
> **Safety note:** Generated Python code runs in a subprocess inside a temporary directory with a timeout; this is not a full OS/container sandbox. The calculator uses a restricted AST evaluator, never raw `eval`.

*Full architecture diagram, setup steps, and live demo script will be completed in Phase 8.*
