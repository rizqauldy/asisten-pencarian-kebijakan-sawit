"""Modul Evaluasi Teknis: Membandingkan Semantic Search vs Baseline TF-IDF (Keyword).

Menghasilkan metrik standar Information Retrieval untuk Laporan Eksekutif (maks. 5 hal):
    - Recall@1, Recall@3, Recall@5 (persentase kueri yang dokumen & halamannya tepat masuk Top-K)
    - MRR@5 (Mean Reciprocal Rank — mengukur seberapa tinggi peringkat jawaban benar)
    - Doc-Level Accuracy@1 (ketepatan dokumen sumber pada peringkat pertama)
    - Rata-rata waktu pencarian per kueri (ms)

Cara menjalankan:
    python src/evaluate.py
    python src/evaluate.py --baseline-only   # jika hanya ingin menguji baseline TF-IDF
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import (
    CHUNKS_PATH,
    EVAL_QUERIES_PATH,
    EVAL_REPORT_JSON_PATH,
    EVAL_REPORT_MD_PATH,
)


# ---------------------------------------------------------------------------
# Baseline TF-IDF (menggunakan scikit-learn jika tersedia, atau fallback NumPy)
# ---------------------------------------------------------------------------
class TfidfBaselineSearcher:
    """Pencarian berbasis kata kunci (TF-IDF + Cosine Similarity) sebagai pembanding."""

    def __init__(self, chunks: List[dict]) -> None:
        self.chunks = chunks
        self._use_sklearn = False
        try:
            from sklearn.feature_extraction.text import TfidfVectorizer

            self._vectorizer = TfidfVectorizer(lowercase=True, ngram_range=(1, 2))
            self._matrix = self._vectorizer.fit_transform([c["chunk_text"] for c in chunks])
            self._use_sklearn = True
        except ImportError:
            self._build_pure_numpy_tfidf()

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", text.lower())

    def _build_pure_numpy_tfidf(self) -> None:
        docs_tokens = [self._tokenize(c["chunk_text"]) for c in self.chunks]
        df: Counter = Counter()
        for toks in docs_tokens:
            for t in set(toks):
                df[t] += 1

        n_docs = len(docs_tokens)
        self._vocab = {term: idx for idx, term in enumerate(sorted(df.keys()))}
        self._idf = np.zeros(len(self._vocab), dtype=np.float32)
        for term, idx in self._vocab.items():
            self._idf[idx] = math.log((1 + n_docs) / (1 + df[term])) + 1.0

        mat = np.zeros((n_docs, len(self._vocab)), dtype=np.float32)
        for row_idx, toks in enumerate(docs_tokens):
            counts = Counter(toks)
            for term, cnt in counts.items():
                col_idx = self._vocab[term]
                mat[row_idx, col_idx] = (1.0 + math.log(cnt)) * self._idf[col_idx]

        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        self._np_matrix = mat / norms

    def search(self, query: str, top_k: int = 5) -> List[dict]:
        if not query.strip():
            return []

        if self._use_sklearn:
            q_vec = self._vectorizer.transform([query])
            scores = (self._matrix @ q_vec.T).toarray().ravel()
        else:
            toks = self._tokenize(query)
            q_vec = np.zeros(len(self._vocab), dtype=np.float32)
            counts = Counter(toks)
            for term, cnt in counts.items():
                if term in self._vocab:
                    idx = self._vocab[term]
                    q_vec[idx] = (1.0 + math.log(cnt)) * self._idf[idx]
            norm = float(np.linalg.norm(q_vec))
            if norm > 0:
                q_vec = q_vec / norm
            scores = self._np_matrix @ q_vec

        top_indices = np.argsort(scores)[::-1][:top_k]
        results = []
        for rank, idx in enumerate(top_indices, start=1):
            c = self.chunks[int(idx)]
            score = float(scores[int(idx)])
            results.append(
                {
                    "rank": rank,
                    "score": round(score, 4),
                    "score_pct": round(score * 100, 2),
                    "chunk_id": c["chunk_id"],
                    "doc_name": c["doc_name"],
                    "category": c["category"],
                    "page_number": c["page_number"],
                    "chunk_text": c["chunk_text"],
                }
            )
        return results


# ---------------------------------------------------------------------------
# Perhitungan Metrik Evaluasi
# ---------------------------------------------------------------------------
def evaluate_method(
    name: str,
    search_fn: Callable[[str, int], List[dict]],
    eval_queries: List[dict],
    top_k: int = 5,
) -> dict:
    """Jalankan evaluasi untuk satu metode pencarian dan kembalikan metrik lengkap."""
    r1_hits = 0
    r3_hits = 0
    r5_hits = 0
    doc_at_1_hits = 0
    reciprocal_ranks: List[float] = []
    latencies_ms: List[float] = []
    per_query: List[dict] = []

    for item in eval_queries:
        q = item["query"]
        exp_doc = item["expected_doc"]
        exp_pages = set(item["expected_pages"])

        t0 = time.perf_counter()
        results = search_fn(q, top_k)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        latencies_ms.append(elapsed_ms)

        first_hit_rank = None
        for r in results:
            if r["doc_name"] == exp_doc and r["page_number"] in exp_pages:
                first_hit_rank = r["rank"]
                break

        doc_hit_1 = bool(results and results[0]["doc_name"] == exp_doc)
        if doc_hit_1:
            doc_at_1_hits += 1

        if first_hit_rank is not None:
            reciprocal_ranks.append(1.0 / first_hit_rank)
            if first_hit_rank <= 1:
                r1_hits += 1
            if first_hit_rank <= 3:
                r3_hits += 1
            if first_hit_rank <= 5:
                r5_hits += 1
        else:
            reciprocal_ranks.append(0.0)

        top1 = results[0] if results else {}
        per_query.append(
            {
                "id": item["id"],
                "query_type": item.get("query_type", "faktual"),
                "query": q,
                "expected_doc": exp_doc,
                "expected_pages": sorted(exp_pages),
                "first_hit_rank": first_hit_rank,
                "top1_doc": top1.get("doc_name"),
                "top1_page": top1.get("page_number"),
                "top1_score": top1.get("score"),
                "latency_ms": round(elapsed_ms, 2),
            }
        )

    n = len(eval_queries)
    summary = {
        "method": name,
        "num_queries": n,
        "recall_at_1": round(r1_hits / n, 4),
        "recall_at_3": round(r3_hits / n, 4),
        "recall_at_5": round(r5_hits / n, 4),
        "mrr_at_5": round(sum(reciprocal_ranks) / n, 4),
        "doc_accuracy_at_1": round(doc_at_1_hits / n, 4),
        "avg_latency_ms": round(sum(latencies_ms) / n, 2),
        "per_query": per_query,
    }
    return summary


def format_markdown_report(reports: List[dict]) -> str:
    """Bangun laporan Markdown siap pakai untuk Laporan Eksekutif."""
    lines = [
        "# Laporan Evaluasi Teknis — Asisten Pencarian Kebijakan Sawit",
        "",
        "## 1. Ringkasan Perbandingan Metrik (18 Kueri Uji Lintas 3 Dokumen)",
        "",
        "| Metode | Recall@1 | Recall@3 | Recall@5 | MRR@5 | Akurasi Dokumen@1 | Rata-rata Latensi |",
        "| :--- | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for rep in reports:
        lines.append(
            f"| **{rep['method']}** | "
            f"{rep['recall_at_1']*100:.1f}% | "
            f"{rep['recall_at_3']*100:.1f}% | "
            f"{rep['recall_at_5']*100:.1f}% | "
            f"{rep['mrr_at_5']:.4f} | "
            f"{rep['doc_accuracy_at_1']*100:.1f}% | "
            f"{rep['avg_latency_ms']:.2f} ms |"
        )

    lines.extend(["", "## 2. Detail Hasil per Kueri", ""])
    primary = reports[0]
    lines.append(f"Detail berikut berasal dari metode utama: **{primary['method']}**.")
    lines.append("")
    lines.append("| ID | Tipe | Target Dokumen (Hal.) | Rank Tepat | Top-1 Hasil (Hal., Skor) |")
    lines.append("| :--- | :--- | :--- | :---: | :--- |")
    for q in primary["per_query"]:
        rank_str = f"#{q['first_hit_rank']}" if q["first_hit_rank"] else "Miss"
        exp_pages_str = ", ".join(str(p) for p in q["expected_pages"])
        lines.append(
            f"| {q['id']} | {q['query_type']} | "
            f"`{q['expected_doc']}` ({exp_pages_str}) | "
            f"{rank_str} | "
            f"`{q['top1_doc']}` (Hal. {q['top1_page']}, {q['top1_score']}) |"
        )

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluasi Semantic Search dibandingkan dengan Baseline TF-IDF"
    )
    parser.add_argument(
        "--baseline-only",
        action="store_true",
        help="Hanya jalankan evaluasi baseline TF-IDF (tanpa memuat model embedding)",
    )
    args = parser.parse_args()

    with open(CHUNKS_PATH, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    with open(EVAL_QUERIES_PATH, "r", encoding="utf-8") as f:
        eval_queries = json.load(f)

    reports: List[dict] = []

    if not args.baseline_only:
        from semantic_search import SemanticSearcher

        searcher = SemanticSearcher()
        # Warm-up 1x agar latensi tidak dipengaruhi inisialisasi awal model
        _ = searcher.search("kelapa sawit", top_k=1)
        sem_report = evaluate_method(
            name=f"Semantic Search ({searcher.model_name})",
            search_fn=lambda q, k: searcher.search(q, top_k=k),
            eval_queries=eval_queries,
            top_k=5,
        )
        reports.append(sem_report)

    tfidf_searcher = TfidfBaselineSearcher(chunks)
    tfidf_report = evaluate_method(
        name="Baseline TF-IDF (Keyword)",
        search_fn=lambda q, k: tfidf_searcher.search(q, top_k=k),
        eval_queries=eval_queries,
        top_k=5,
    )
    reports.append(tfidf_report)

    EVAL_REPORT_JSON_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(EVAL_REPORT_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(reports, f, ensure_ascii=False, indent=2)

    md_text = format_markdown_report(reports)
    with open(EVAL_REPORT_MD_PATH, "w", encoding="utf-8") as f:
        f.write(md_text)

    print(md_text)
    print(f"[OK] Laporan JSON : {EVAL_REPORT_JSON_PATH}")
    print(f"[OK] Laporan MD   : {EVAL_REPORT_MD_PATH}")


if __name__ == "__main__":
    main()
