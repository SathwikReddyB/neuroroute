"""Hybrid document retrieval combining rank-bm25 and FAISS cosine similarity."""

from __future__ import annotations

import re
import time
from pathlib import Path

import faiss
import numpy as np
from pydantic import BaseModel, Field
from rank_bm25 import BM25Okapi

from app.models.base import BaseEmbeddingModel


DEFAULT_DOCS_DIR = Path(__file__).resolve().parents[2] / "eval" / "docs"
_TOKEN_RE = re.compile(r"[a-z0-9]+(?:[._-][a-z0-9]+)*")


class RetrievedChunk(BaseModel):
    """A single retrieved document chunk with BM25, vector, and fused scores."""

    chunk_id: str
    source_doc: str
    title: str
    text: str
    bm25_score: float = 0.0
    vector_score: float = 0.0
    hybrid_score: float = 0.0


class RetrievalResult(BaseModel):
    """Structured output of a hybrid retrieval query."""

    success: bool
    query: str
    chunks: list[RetrievedChunk] = Field(default_factory=list)
    vector_used: bool = False
    latency_ms: float = 0.0
    load_duration_ms: float = 0.0
    inference_latency_ms: float = 0.0
    cost_units_estimate: float = 0.0
    error: str | None = None


def tokenize_for_bm25(text: str) -> list[str]:
    """Tokenize preserving compound identifiers (e.g. AES-256-GCM) and sub-tokens."""
    tokens: list[str] = []
    for tok in _TOKEN_RE.findall(text.lower()):
        tokens.append(tok)
        parts = re.split(r"[._-]", tok)
        if len(parts) > 1:
            tokens.extend(p for p in parts if p)
    return tokens


def _chunk_markdown_doc(path: Path, max_chars: int = 1200) -> list[RetrievedChunk]:
    raw = path.read_text(encoding="utf-8").strip()
    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
    title = lines[0].lstrip("#").strip() if lines and lines[0].startswith("#") else path.stem
    body_lines = lines[1:] if lines and lines[0].startswith("#") else lines
    body = "\n".join(body_lines)

    if len(raw) <= max_chars:
        return [
            RetrievedChunk(
                chunk_id=f"{path.name}#0",
                source_doc=path.name,
                title=title,
                text=f"{title}\n{body}".strip(),
            )
        ]

    chunks: list[RetrievedChunk] = []
    buf: list[str] = []
    cur_len = 0
    idx = 0
    for line in body_lines:
        if buf and cur_len + len(line) > max_chars:
            chunks.append(
                RetrievedChunk(
                    chunk_id=f"{path.name}#{idx}",
                    source_doc=path.name,
                    title=title,
                    text=f"{title}\n" + "\n".join(buf),
                )
            )
            idx += 1
            buf = [line]
            cur_len = len(line)
        else:
            buf.append(line)
            cur_len += len(line)
    if buf:
        chunks.append(
            RetrievedChunk(
                chunk_id=f"{path.name}#{idx}",
                source_doc=path.name,
                title=title,
                text=f"{title}\n" + "\n".join(buf),
            )
        )
    return chunks


class HybridRetriever:
    """BM25 + FAISS hybrid retriever with Reciprocal Rank Fusion."""

    def __init__(
        self,
        embedding_model: BaseEmbeddingModel | None = None,
        docs_dir: str | Path = DEFAULT_DOCS_DIR,
    ) -> None:
        self.docs_dir = Path(docs_dir)
        self._embedding_model = embedding_model
        self._chunks: list[RetrievedChunk] = []
        self._bm25: BM25Okapi | None = None
        self._faiss_index: faiss.IndexFlatIP | None = None
        self._built = False

    def build_index(self) -> None:
        """Load documents, build BM25 index, and build FAISS index if embeddings succeed."""
        doc_paths = sorted(self.docs_dir.glob("*.md"))
        if not doc_paths:
            raise FileNotFoundError(f"No markdown documents found in {self.docs_dir}")

        chunks: list[RetrievedChunk] = []
        for path in doc_paths:
            chunks.extend(_chunk_markdown_doc(path))
        self._chunks = chunks

        tokenized_corpus = [tokenize_for_bm25(c.text) for c in chunks]
        self._bm25 = BM25Okapi(tokenized_corpus)

        self._faiss_index = None
        if self._embedding_model is not None:
            emb_resp = self._embedding_model.embed([c.text for c in chunks])
            if emb_resp.success and len(emb_resp.embeddings) == len(chunks):
                matrix = np.asarray(emb_resp.embeddings, dtype=np.float32)
                faiss.normalize_L2(matrix)
                index = faiss.IndexFlatIP(matrix.shape[1])
                index.add(matrix)
                self._faiss_index = index

        self._built = True

    def retrieve(self, query: str, top_k: int = 3) -> RetrievalResult:
        """Retrieve top_k chunks via BM25 + FAISS hybrid ranking."""
        started = time.perf_counter()
        if not self._built:
            self.build_index()

        assert self._bm25 is not None
        if not query.strip():
            return RetrievalResult(success=False, query=query, error="Empty retrieval query")

        q_tokens = tokenize_for_bm25(query)
        bm25_raw = self._bm25.get_scores(q_tokens)
        n_chunks = len(self._chunks)

        bm25_order = np.argsort(-bm25_raw)
        bm25_ranks = {int(idx): rank + 1 for rank, idx in enumerate(bm25_order)}

        vector_scores = np.zeros(n_chunks, dtype=np.float32)
        vector_ranks: dict[int, int] = {}
        vector_used = False
        load_ms = 0.0
        cost_est = 0.0

        if self._embedding_model is not None and self._faiss_index is not None:
            q_emb = self._embedding_model.embed([query])
            load_ms = q_emb.load_duration_ms
            cost_est = q_emb.cost_units_estimate
            if q_emb.success and q_emb.embeddings:
                q_vec = np.asarray(q_emb.embeddings, dtype=np.float32)
                faiss.normalize_L2(q_vec)
                scores, indices = self._faiss_index.search(q_vec, n_chunks)
                for rank, (idx, score) in enumerate(zip(indices[0], scores[0]), start=1):
                    if idx >= 0:
                        vector_scores[int(idx)] = float(score)
                        vector_ranks[int(idx)] = rank
                vector_used = True

        # Combine BM25 + Vector using Reciprocal Rank Fusion + normalized score tie-break
        bm25_max = float(np.max(bm25_raw)) if np.max(bm25_raw) > 0 else 1.0
        vec_max = float(np.max(vector_scores)) if vector_used and np.max(vector_scores) > 0 else 1.0

        scored: list[tuple[float, int]] = []
        for idx in range(n_chunks):
            rrf = 1.0 / (60.0 + bm25_ranks[idx])
            norm_bm25 = float(bm25_raw[idx]) / bm25_max if bm25_raw[idx] > 0 else 0.0
            if vector_used and idx in vector_ranks:
                rrf += 1.0 / (60.0 + vector_ranks[idx])
                norm_vec = max(0.0, float(vector_scores[idx])) / vec_max
                hybrid = rrf + 0.01 * (norm_bm25 + norm_vec)
            else:
                hybrid = rrf + 0.01 * norm_bm25
            scored.append((hybrid, idx))

        scored.sort(key=lambda pair: pair[0], reverse=True)
        top_chunks: list[RetrievedChunk] = []
        for hybrid_score, idx in scored[:top_k]:
            base = self._chunks[idx]
            top_chunks.append(
                RetrievedChunk(
                    chunk_id=base.chunk_id,
                    source_doc=base.source_doc,
                    title=base.title,
                    text=base.text,
                    bm25_score=round(float(bm25_raw[idx]), 4),
                    vector_score=round(float(vector_scores[idx]), 4),
                    hybrid_score=round(float(hybrid_score), 6),
                )
            )

        elapsed_ms = round((time.perf_counter() - started) * 1000.0, 2)
        infer_ms = round(max(0.0, elapsed_ms - load_ms), 2)
        return RetrievalResult(
            success=True,
            query=query,
            chunks=top_chunks,
            vector_used=vector_used,
            latency_ms=elapsed_ms,
            load_duration_ms=load_ms,
            inference_latency_ms=infer_ms,
            cost_units_estimate=cost_est,
        )
