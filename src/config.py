"""Konfigurasi terpusat untuk modul Data Processing dan Semantic Search."""

from pathlib import Path

# ---------------------------------------------------------------------------
# Direktori sumber (drive E:) - Modul Data Processing (Rizq)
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
# Direktori lokal & output
# ---------------------------------------------------------------------------
LOCAL_DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_FILE = "processed_chunks.json"

# ---------------------------------------------------------------------------
# Parameter chunking - Modul Data Processing (Rizq)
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

# ---------------------------------------------------------------------------
# Parameter Embedding & Semantic Search - Modul NLP (Akmal)
# ---------------------------------------------------------------------------
# Model multilingual-e5-small dipilih karena:
# 1. Mendukung lintas bahasa (ID & EN pada Sustainability Report AAL 2025)
# 2. Ringan di CPU (~470 MB, 384 dimensi) dengan akurasi retrieval tinggi
EMBEDDING_MODEL_NAME = "intfloat/multilingual-e5-small"

# Prefiks khusus keluarga model E5 (otomatis diabaikan jika model bukan E5)
E5_PASSAGE_PREFIX = "passage: "
E5_QUERY_PREFIX = "query: "

# File output indeks vektor & metadata
CHUNKS_PATH = OUTPUT_DIR / OUTPUT_FILE
EMBEDDINGS_FILE = "chunk_embeddings.npy"
EMBEDDINGS_PATH = OUTPUT_DIR / EMBEDDINGS_FILE
INDEX_META_FILE = "index_meta.json"
INDEX_META_PATH = OUTPUT_DIR / INDEX_META_FILE

# Parameter default pencarian
EMBEDDING_BATCH_SIZE = 32
DEFAULT_TOP_K = 5
DEFAULT_MIN_SCORE = 0.0

# ---------------------------------------------------------------------------
# Parameter Evaluasi Teknis - Modul NLP (Akmal)
# ---------------------------------------------------------------------------
EVAL_QUERIES_PATH = LOCAL_DATA_DIR / "eval_queries.json"
EVAL_REPORT_JSON_PATH = OUTPUT_DIR / "evaluation_report.json"
EVAL_REPORT_MD_PATH = OUTPUT_DIR / "evaluation_report.md"
