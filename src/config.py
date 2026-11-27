"""Konfigurasi terpusat untuk modul Data Processing (Ekstraksi & Text Chunking)."""

from pathlib import Path

# ---------------------------------------------------------------------------
# Direktori sumber (drive E:)
# ---------------------------------------------------------------------------
SOURCE_DIR = Path("E:/")

# Mapping file sumber ke kategori dokumen
SOURCE_FILES = {
    "Sustainability-Report-AAL-2025-1.pdf": "Kebijakan Internal Korporasi",
    "SKKNI 2019-237.pdf": "Standar Operasional Teknis",
    "Permentan_05-2025.pdf": "Regulasi Eksternal Pemerintah",
}

# ---------------------------------------------------------------------------
# Direktori root proyek (parent dari src/)
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Direktori lokal (opsional, untuk portabilitas ke mesin lain)
# ---------------------------------------------------------------------------
LOCAL_DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_FILE = "processed_chunks.json"

# ---------------------------------------------------------------------------
# Parameter chunking
# ---------------------------------------------------------------------------
CHUNK_SIZE = 700
CHUNK_OVERLAP = 120

# Separator hierarkis (dari yang lebih spesifik ke umum)
SEPARATORS = [
    "\nPasal ",
    "\nKODE UNIT",
    "\nPANDUAN PENILAIAN",
    "\n\n",
    "\n",
    ". ",
    " ",
]

# ---------------------------------------------------------------------------
# Aturan regex noise per dokumen: daftar (pattern, replacement)
# ---------------------------------------------------------------------------
NOISE_RULES = {
    "Sustainability-Report-AAL-2025-1.pdf": [
        (r"PT Astra Agro Lestari Tbk\s*-\s*Sustainability Report 2025\s*\d+", ""),  # header
        (r"\[OJK [^\]]*\]", ""),  # referensi OJK
        (r"\[GRI [^\]]*\]", ""),  # referensi GRI
        (r"\s+", " "),            # collapse whitespace
    ],
    "SKKNI 2019-237.pdf": [
        (r"\n\s*\d+\s*\n", "\n"),  # nomor halaman footer
        (r"\s+", " "),             # collapse whitespace
    ],
    "Permentan_05-2025.pdf": [
        (r"PERATURAN MENTERI PERTANIAN REPUBLIK INDONESIA[^\n]*", ""),  # header panjang
        (r"-\d+-\s*", ""),         # nomor halaman "-2-"
        (r"NTERI PERTANIAN[^\n]*", ""),  # potongan watermark/header
        (r"\s+", " "),             # collapse whitespace
    ],
}