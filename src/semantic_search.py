"""Modul Semantic Search: Pencarian paragraf kebijakan & SOP berbasis kemiripan makna.

Dirancang agar mudah diintegrasikan dengan antarmuka Streamlit / Gradio (modul Nayla)
serta dapat dijalankan langsung melalui terminal (CLI) untuk pengujian cepat.

Contoh penggunaan di Streamlit / Gradio:
    from src.semantic_search import SemanticSearcher

    searcher = SemanticSearcher()
    results = searcher.search(
        query="Apa syarat maksimal luas lahan peremajaan sawit rakyat?",
        top_k=5,
        category=None,          # opsional: filter kategori
        min_score=0.0,          # opsional: ambang batas skor (0.0 - 1.0)
        deduplicate_pages=False # opsional: True agar maksimal 1 chunk per halaman
    )
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Callable, List, Optional

import numpy as np

# Pastikan impor dari folder src/ selalu bekerja dari direktori mana pun
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import (
    CHUNKS_PATH,
    DEFAULT_MIN_SCORE,
    DEFAULT_TOP_K,
    E5_QUERY_PREFIX,
    EMBEDDING_MODEL_NAME,
    EMBEDDINGS_PATH,
    INDEX_META_PATH,
)


class SemanticSearcher:
    """Mesin pencarian semantik berbasis Cosine Similarity pada vektor embedding."""

    def __init__(
        self,
        chunks_path: Path = CHUNKS_PATH,
        embeddings_path: Path = EMBEDDINGS_PATH,
        meta_path: Path = INDEX_META_PATH,
        model_name: Optional[str] = None,
        device: Optional[str] = None,
        encoder: Optional[Callable[[str], np.ndarray]] = None,
    ) -> None:
        """Inisialisasi searcher dengan memuat chunk, embedding, dan model.

        Args:
            chunks_path: Lokasi file JSON hasil chunking (`processed_chunks.json`).
            embeddings_path: Lokasi file matriks vektor (`chunk_embeddings.npy`).
            meta_path: Lokasi file metadata indeks (`index_meta.json`).
            model_name: Override nama model (default mengikuti `index_meta.json`).
            device: 'cpu' atau 'cuda' (default otomatis).
            encoder: Fungsi encoder kustom (opsional, berguna untuk unit testing).
        """
        self.chunks_path = Path(chunks_path)
        self.embeddings_path = Path(embeddings_path)
        self.meta_path = Path(meta_path)
        self.device = device
        self._custom_encoder = encoder
        self._model = None

        self.chunks: List[dict] = self._load_chunks()
        self.metadata: dict = self._load_metadata()
        self.embeddings: np.ndarray = self._load_embeddings()

        if len(self.chunks) != self.embeddings.shape[0]:
            raise ValueError(
                f"Jumlah chunk ({len(self.chunks)}) tidak sama dengan jumlah vektor "
                f"embedding ({self.embeddings.shape[0]}). Jalankan ulang `python src/build_index.py`."
            )

        self.model_name: str = model_name or self.metadata.get("model_name", EMBEDDING_MODEL_NAME)
        if "query_prefix" in self.metadata:
            self.query_prefix: str = self.metadata["query_prefix"]
        else:
            self.query_prefix = E5_QUERY_PREFIX if "e5" in self.model_name.lower() else ""

        # Pastikan seluruh vektor korpus ter-normalisasi L2 untuk dot-product cosine similarity
        norms = np.linalg.norm(self.embeddings, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        self.embeddings = (self.embeddings / norms).astype(np.float32)

    def _load_chunks(self) -> List[dict]:
        if not self.chunks_path.exists():
            raise FileNotFoundError(
                f"File chunk tidak ditemukan: {self.chunks_path}."
            )
        with open(self.chunks_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def _load_metadata(self) -> dict:
        if self.meta_path.exists():
            with open(self.meta_path, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _load_embeddings(self) -> np.ndarray:
        if not self.embeddings_path.exists():
            raise FileNotFoundError(
                f"File embedding tidak ditemukan: {self.embeddings_path}. "
                "Jalankan terlebih dahulu: python src/build_index.py"
            )
        return np.load(self.embeddings_path)

    def _ensure_model(self) -> None:
        """Muat model SentenceTransformer secara lazy saat pertama kali dibutuhkan."""
        if self._custom_encoder is None and self._model is None:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name, device=self.device)

    def encode_query(self, query: str) -> np.ndarray:
        """Ubah teks pertanyaan pengguna menjadi vektor 1D ter-normalisasi L2."""
        clean_query = query.strip()
        if self._custom_encoder is not None:
            vec = np.asarray(self._custom_encoder(clean_query), dtype=np.float32).reshape(-1)
        else:
            self._ensure_model()
            formatted = f"{self.query_prefix}{clean_query}"
            vec = self._model.encode(
                formatted,
                convert_to_numpy=True,
                normalize_embeddings=True,
            )
            vec = np.asarray(vec, dtype=np.float32).reshape(-1)

        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec = vec / norm
        return vec

    def search(
        self,
        query: str,
        top_k: int = DEFAULT_TOP_K,
        category: Optional[str] = None,
        doc_name: Optional[str] = None,
        min_score: float = DEFAULT_MIN_SCORE,
        deduplicate_pages: bool = False,
    ) -> List[dict]:
        """Cari paragraf kebijakan/SOP yang paling relevan dengan pertanyaan pengguna.

        Args:
            query: Pertanyaan pengguna dalam bahasa alami (ID atau EN).
            top_k: Jumlah maksimal hasil yang dikembalikan (default: 5).
            category: Filter kategori dokumen (opsional, mis. "Regulasi Eksternal Pemerintah").
            doc_name: Filter nama file PDF (opsional, mis. "Permentan_05-2025.pdf").
            min_score: Skor cosine similarity minimum agar hasil ditampilkan (0.0 - 1.0).
            deduplicate_pages: Jika True, hanya tampilkan 1 chunk terbaik per (doc_name, page_number)
                — berguna untuk dokumen bilingual seperti Sustainability Report AAL 2025.

        Returns:
            Daftar dict terurut dari skor tertinggi:
            [
                {
                    "rank": 1,
                    "score": 0.8642,
                    "score_pct": 86.42,
                    "chunk_id": "...",
                    "doc_name": "...",
                    "category": "...",
                    "page_number": 12,
                    "chunk_text": "..."
                },
                ...
            ]
        """
        if not query or not query.strip():
            return []
        if top_k <= 0:
            return []

        query_vec = self.encode_query(query)

        # Cosine similarity = dot product karena vektor sudah ter-normalisasi L2
        scores = self.embeddings @ query_vec

        # Urutkan indeks dari skor tertinggi ke terendah
        sorted_indices = np.argsort(scores)[::-1]

        results: List[dict] = []
        seen_pages = set()

        for idx in sorted_indices:
            score = float(scores[idx])
            if score < min_score:
                break

            chunk = self.chunks[int(idx)]

            if category and category != "Semua Kategori" and chunk["category"] != category:
                continue
            if doc_name and doc_name != "Semua Dokumen" and chunk["doc_name"] != doc_name:
                continue

            if deduplicate_pages:
                page_key = (chunk["doc_name"], chunk["page_number"])
                if page_key in seen_pages:
                    continue
                seen_pages.add(page_key)

            results.append(
                {
                    "rank": len(results) + 1,
                    "score": round(score, 4),
                    "score_pct": round(score * 100, 2),
                    "chunk_id": chunk["chunk_id"],
                    "doc_name": chunk["doc_name"],
                    "category": chunk["category"],
                    "page_number": chunk["page_number"],
                    "chunk_text": chunk["chunk_text"],
                }
            )
            if len(results) >= top_k:
                break

        return results

    def get_categories(self) -> List[str]:
        """Daftar kategori dokumen unik (siap dipakai untuk dropdown filter UI)."""
        return sorted({c["category"] for c in self.chunks})

    def get_documents(self) -> List[str]:
        """Daftar nama dokumen unik (siap dipakai untuk dropdown filter UI)."""
        return sorted({c["doc_name"] for c in self.chunks})

    def get_stats(self) -> dict:
        """Ringkasan statistik indeks untuk ditampilkan di sidebar / dashboard UI."""
        return {
            "model_name": self.model_name,
            "num_chunks": len(self.chunks),
            "embedding_dim": int(self.embeddings.shape[1]),
            "num_documents": len(self.get_documents()),
            "categories": self.get_categories(),
            "documents": self.get_documents(),
        }


# ---------------------------------------------------------------------------
# Helper singleton praktis untuk integrasi cepat di Streamlit / Gradio
# ---------------------------------------------------------------------------
_DEFAULT_SEARCHER: Optional[SemanticSearcher] = None


def get_searcher() -> SemanticSearcher:
    """Ambil instance global SemanticSearcher (memuat indeks hanya sekali)."""
    global _DEFAULT_SEARCHER
    if _DEFAULT_SEARCHER is None:
        _DEFAULT_SEARCHER = SemanticSearcher()
    return _DEFAULT_SEARCHER


def search_policy(
    query: str,
    top_k: int = DEFAULT_TOP_K,
    category: Optional[str] = None,
    doc_name: Optional[str] = None,
    min_score: float = DEFAULT_MIN_SCORE,
    deduplicate_pages: bool = False,
) -> List[dict]:
    """Fungsi satu baris untuk mencari kebijakan/SOP relevan."""
    return get_searcher().search(
        query=query,
        top_k=top_k,
        category=category,
        doc_name=doc_name,
        min_score=min_score,
        deduplicate_pages=deduplicate_pages,
    )


# ---------------------------------------------------------------------------
# Antarmuka CLI untuk pengujian cepat dari terminal
# ---------------------------------------------------------------------------
def _print_results(results: List[dict], elapsed_ms: float) -> None:
    print(f"\nDitemukan {len(results)} hasil dalam {elapsed_ms:.1f} ms:")
    print("=" * 72)
    for r in results:
        print(
            f"#{r['rank']} | Skor: {r['score']:.4f} ({r['score_pct']:.1f}%) | "
            f"{r['doc_name']} (Hal. {r['page_number']})"
        )
        print(f"    Kategori : {r['category']}")
        preview = r["chunk_text"][:320] + ("..." if len(r["chunk_text"]) > 320 else "")
        print(f"    Teks     : {preview}")
        print("-" * 72)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Uji pencarian semantik kebijakan & SOP kelapa sawit melalui CLI"
    )
    parser.add_argument("--query", "-q", type=str, default=None, help="Pertanyaan uji")
    parser.add_argument("--top-k", "-k", type=int, default=DEFAULT_TOP_K, help="Jumlah hasil teratas")
    parser.add_argument("--category", "-c", type=str, default=None, help="Filter kategori dokumen")
    parser.add_argument("--doc", "-d", type=str, default=None, help="Filter nama dokumen PDF")
    parser.add_argument(
        "--dedup",
        action="store_true",
        help="Tampilkan maksimal 1 chunk terbaik per halaman dokumen",
    )
    args = parser.parse_args()

    searcher = SemanticSearcher()
    stats = searcher.get_stats()
    print(
        f"[OK] Indeks siap | Model: {stats['model_name']} | "
        f"{stats['num_chunks']} chunks ({stats['embedding_dim']}d)"
    )

    if args.query:
        t0 = time.perf_counter()
        results = searcher.search(
            query=args.query,
            top_k=args.top_k,
            category=args.category,
            doc_name=args.doc,
            deduplicate_pages=args.dedup,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        _print_results(results, elapsed_ms)
        return

    print("\nMode interaktif (ketik 'exit' untuk keluar):")
    while True:
        try:
            q = input("\nPertanyaan > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q or q.lower() in {"exit", "quit", "keluar"}:
            break
        t0 = time.perf_counter()
        results = searcher.search(
            query=q,
            top_k=args.top_k,
            category=args.category,
            doc_name=args.doc,
            deduplicate_pages=args.dedup,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        _print_results(results, elapsed_ms)


if __name__ == "__main__":
    main()
