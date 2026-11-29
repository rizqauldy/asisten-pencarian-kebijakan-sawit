"""Modul Indexing: Mengubah chunk teks menjadi vektor embedding dan menyimpannya ke disk.

Jalankan sekali setelah `processed_chunks.json` tersedia:
    python src/build_index.py

Atau dengan model lain dari Hugging Face:
    python src/build_index.py --model sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2

Output:
    - output/chunk_embeddings.npy : Matriks float32 (N_chunks, D) ter-normalisasi L2
    - output/index_meta.json      : Metadata model, dimensi, dan statistik korpus
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Tuple

import numpy as np

# Pastikan impor dari folder src/ selalu bekerja dari direktori mana pun
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import (
    CHUNKS_PATH,
    E5_PASSAGE_PREFIX,
    E5_QUERY_PREFIX,
    EMBEDDING_BATCH_SIZE,
    EMBEDDING_MODEL_NAME,
    EMBEDDINGS_PATH,
    INDEX_META_PATH,
)


def get_model_prefixes(model_name: str) -> Tuple[str, str]:
    """Tentukan prefiks (passage_prefix, query_prefix) sesuai arsitektur model.

    Model keluarga E5 (`intfloat/multilingual-e5-*`) membutuhkan prefiks
    'passage: ' untuk dokumen dan 'query: ' untuk pertanyaan pengguna.
    """
    if "e5" in model_name.lower():
        return E5_PASSAGE_PREFIX, E5_QUERY_PREFIX
    return "", ""


def load_chunks(chunks_path: Path = CHUNKS_PATH) -> List[dict]:
    """Muat daftar chunk hasil preprocessing dari file JSON."""
    if not chunks_path.exists():
        raise FileNotFoundError(
            f"File chunk tidak ditemukan di {chunks_path}. "
            "Pastikan output/processed_chunks.json sudah tersedia."
        )
    with open(chunks_path, "r", encoding="utf-8") as f:
        chunks = json.load(f)
    if not isinstance(chunks, list) or not chunks:
        raise ValueError(f"File {chunks_path} kosong atau tidak berformat list.")
    return chunks


def build_embeddings(
    chunks: List[dict],
    model_name: str = EMBEDDING_MODEL_NAME,
    batch_size: int = EMBEDDING_BATCH_SIZE,
    device: str | None = None,
) -> Tuple[np.ndarray, dict]:
    """Hitung embedding L2-normalized untuk seluruh chunk dan kembalikan (matrix, metadata)."""
    from sentence_transformers import SentenceTransformer

    passage_prefix, query_prefix = get_model_prefixes(model_name)

    print(f"[INFO] Memuat model embedding: {model_name}")
    t0 = time.perf_counter()
    model = SentenceTransformer(model_name, device=device)
    load_sec = time.perf_counter() - t0
    print(f"[INFO] Model siap dalam {load_sec:.2f} detik (device: {model.device})")

    texts = [f"{passage_prefix}{c['chunk_text']}" for c in chunks]

    print(f"[INFO] Menghitung embedding untuk {len(texts)} chunk (batch_size={batch_size})...")
    t1 = time.perf_counter()
    embeddings = model.encode(
        texts,
        batch_size=batch_size,
        show_progress_bar=True,
        convert_to_numpy=True,
        normalize_embeddings=True,
    )
    encode_sec = time.perf_counter() - t1

    embeddings = np.asarray(embeddings, dtype=np.float32)

    doc_counts = dict(Counter(c["doc_name"] for c in chunks))
    cat_counts = dict(Counter(c["category"] for c in chunks))

    metadata = {
        "model_name": model_name,
        "passage_prefix": passage_prefix,
        "query_prefix": query_prefix,
        "normalized": True,
        "num_chunks": int(embeddings.shape[0]),
        "embedding_dim": int(embeddings.shape[1]),
        "dtype": str(embeddings.dtype),
        "encode_time_sec": round(encode_sec, 2),
        "doc_counts": doc_counts,
        "category_counts": cat_counts,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    return embeddings, metadata


def save_index(
    embeddings: np.ndarray,
    metadata: dict,
    embeddings_path: Path = EMBEDDINGS_PATH,
    meta_path: Path = INDEX_META_PATH,
) -> None:
    """Simpan matriks embedding (.npy) dan metadata indeks (.json)."""
    embeddings_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(embeddings_path, embeddings)
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, ensure_ascii=False, indent=2)

    size_mb = embeddings_path.stat().st_size / (1024 * 1024)
    print(f"\n[OK] Embedding disimpan : {embeddings_path} ({embeddings.shape}, {size_mb:.2f} MB)")
    print(f"[OK] Metadata disimpan  : {meta_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Bangun indeks vektor embedding dari output/processed_chunks.json"
    )
    parser.add_argument(
        "--model",
        type=str,
        default=EMBEDDING_MODEL_NAME,
        help=f"Nama model Hugging Face (default: {EMBEDDING_MODEL_NAME})",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=EMBEDDING_BATCH_SIZE,
        help=f"Ukuran batch encoding (default: {EMBEDDING_BATCH_SIZE})",
    )
    parser.add_argument(
        "--device",
        type=str,
        default=None,
        help="Perangkat komputasi: 'cpu' atau 'cuda' (default: otomatis)",
    )
    args = parser.parse_args()

    chunks = load_chunks(CHUNKS_PATH)
    embeddings, metadata = build_embeddings(
        chunks=chunks,
        model_name=args.model,
        batch_size=args.batch_size,
        device=args.device,
    )
    save_index(embeddings, metadata, EMBEDDINGS_PATH, INDEX_META_PATH)
    print(
        f"\n=== Selesai ===\n"
        f"Total chunk : {metadata['num_chunks']}\n"
        f"Dimensi     : {metadata['embedding_dim']}\n"
        f"Waktu encode: {metadata['encode_time_sec']} detik"
    )


if __name__ == "__main__":
    main()
