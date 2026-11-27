"""Modul Data Processing: Ekstraksi PDF, pembersihan noise, dan text chunking hierarkis.

Output: ./output/processed_chunks.json
Skema setiap chunk:
    {
        "chunk_id": str,
        "doc_name": str,
        "category": str,
        "page_number": int,
        "chunk_text": str
    }
"""

from __future__ import annotations

import json
import re
import shutil
from collections import Counter
from pathlib import Path
from typing import List, Tuple

from tqdm import tqdm

from config import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    LOCAL_DATA_DIR,
    NOISE_RULES,
    OUTPUT_DIR,
    OUTPUT_FILE,
    SEPARATORS,
    SOURCE_DIR,
    SOURCE_FILES,
)

# ---------------------------------------------------------------------------
# 1. Ekstraksi teks per halaman
# ---------------------------------------------------------------------------

def extract_pages(pdf_path: Path) -> List[Tuple[int, str]]:
    """Ekstrak teks dari setiap halaman PDF.

    Returns:
        List of (page_number, raw_text), page_number dimulai dari 1.
    """
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    pages: List[Tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        try:
            text = page.extract_text() or ""
        except Exception:
            text = ""
        pages.append((idx, text))
    return pages


# ---------------------------------------------------------------------------
# 2. Pembersihan noise per dokumen
# ---------------------------------------------------------------------------

def clean_text(text: str, doc_name: str) -> str:
    """Bersihkan noise sesuai aturan regex yang didefinisikan di config.NOISE_RULES."""
    rules = NOISE_RULES.get(doc_name, [])
    cleaned = text
    for pattern, replacement in rules:
        cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.strip()
    return cleaned


# ---------------------------------------------------------------------------
# 3. Recursive chunking dengan separator hierarkis
# ---------------------------------------------------------------------------

def _split_by_separator(text: str, separator: str) -> List[str]:
    """Bagi teks berdasarkan separator, mempertahankan separator di bagian awal setiap potong."""
    if separator == "":
        return list(text)
    parts = text.split(separator)
    result: List[str] = []
    for i, part in enumerate(parts):
        if i == 0:
            result.append(part)
        else:
            result.append(separator + part)
    return result


def _recursive_chunk(
    text: str,
    separators: List[str],
    chunk_size: int,
    chunk_overlap: int,
) -> List[str]:
    """Pecah teks secara rekursif menggunakan hierarki separator."""
    if not text:
        return []

    if len(text) <= chunk_size:
        return [text]

    separator = separators[0] if separators else ""
    if len(separators) > 1:
        best_separator = separators[0]
        best_max_part = float("inf")
        for sep in separators:
            parts = text.split(sep)
            if len(parts) > 1:
                max_part = max(len(p) for p in parts)
                if max_part < best_max_part:
                    best_max_part = max_part
                    best_separator = sep
        separator = best_separator

    if separator == "":
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start = end - chunk_overlap if end < len(text) else end
        return chunks

    parts = _split_by_separator(text, separator)

    chunks: List[str] = []
    current = ""
    for part in parts:
        if len(current) + len(part) <= chunk_size:
            current += part
        else:
            if current:
                chunks.append(current)
            if chunk_overlap > 0 and current:
                overlap_text = current[-chunk_overlap:]
                current = overlap_text + part
            else:
                current = part

            if len(current) > chunk_size:
                if current[:chunk_size]:
                    chunks.append(current[:chunk_size])
                remaining = current[chunk_size:]
                sub_chunks = _recursive_chunk(
                    remaining, separators[1:], chunk_size, chunk_overlap
                )
                chunks.extend(sub_chunks)
                current = ""

    if current:
        chunks.append(current)

    return chunks


def chunk_text(
    text: str,
    doc_name: str,
    category: str,
    page_number: int,
    chunk_index_offset: int = 0,
) -> List[dict]:
    """Bersihkan dan pecah teks menjadi daftar chunk dengan metadata."""
    cleaned = clean_text(text, doc_name)
    if not cleaned:
        return []

    raw_chunks = _recursive_chunk(cleaned, SEPARATORS, CHUNK_SIZE, CHUNK_OVERLAP)

    chunks: List[dict] = []
    for i, chunk in enumerate(raw_chunks):
        chunk = chunk.strip()
        if not chunk:
            continue
        chunk_id = f"{doc_name}_{page_number}_{i + chunk_index_offset}"
        chunks.append(
            {
                "chunk_id": chunk_id,
                "doc_name": doc_name,
                "category": category,
                "page_number": page_number,
                "chunk_text": chunk,
            }
        )
    return chunks


# ---------------------------------------------------------------------------
# 4. Proses semua dokumen
# ---------------------------------------------------------------------------

def process_all_documents(
    source_dir: Path = SOURCE_DIR,
    source_files: dict = SOURCE_FILES,
    copy_to_local: bool = False,
    local_data_dir: Path = LOCAL_DATA_DIR,
) -> List[dict]:
    """Ekstraksi dan chunking semua dokumen sumber."""
    all_chunks: List[dict] = []

    if copy_to_local:
        local_data_dir.mkdir(parents=True, exist_ok=True)
        for file_name in source_files:
            src = source_dir / file_name
            dst = local_data_dir / file_name
            if src.exists() and not dst.exists():
                shutil.copy2(src, dst)
                print(f"[COPY] {file_name} -> {dst}")
            elif not src.exists():
                print(f"[WARN] File sumber tidak ditemukan: {src}")

    for file_name, category in tqdm(
        source_files.items(), desc="Memproses dokumen", unit="file"
    ):
        pdf_path = source_dir / file_name
        if not pdf_path.exists():
            print(f"[WARN] Melewatkan {file_name}: file tidak ditemukan di {source_dir}")
            continue

        print(f"\n[INFO] Memproses: {file_name} (Kategori: {category})")
        pages = extract_pages(pdf_path)

        for page_number, raw_text in tqdm(
            pages, desc=f"  Halaman {file_name}", unit="halaman", leave=False
        ):
            chunks = chunk_text(
                text=raw_text,
                doc_name=file_name,
                category=category,
                page_number=page_number,
            )
            all_chunks.extend(chunks)

    return all_chunks


# ---------------------------------------------------------------------------
# 5. Simpan hasil ke JSON
# ---------------------------------------------------------------------------

def save_json(
    chunks: List[dict],
    output_dir: Path = OUTPUT_DIR,
    output_file: str = "processed_chunks.json",
) -> Path:
    """Simpan daftar chunk ke file JSON."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / output_file
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    print(f"\n[OK] Disimpan: {output_path} ({len(chunks)} chunk)")
    return output_path


# ---------------------------------------------------------------------------
# 6. Titik masuk utama
# ---------------------------------------------------------------------------

def main() -> None:
    """Jalankan ekstraksi & chunking semua dokumen, lalu simpan ke JSON."""
    chunks = process_all_documents(copy_to_local=False)
    save_json(chunks)

    doc_counter = Counter(c["doc_name"] for c in chunks)
    print("\n=== Ringkasan Chunk per Dokumen ===")
    for doc_name, count in doc_counter.items():
        print(f"  {doc_name}: {count} chunk")
    print(f"Total: {len(chunks)} chunk")


if __name__ == "__main__":
    main()