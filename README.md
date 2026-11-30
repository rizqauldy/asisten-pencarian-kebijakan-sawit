# Asisten Pencarian Kebijakan dan SOP Industri Kelapa Sawit

**Enterprise Knowledge Assistant** — PjBL Mata Kuliah Natural Language Processing (Kelompok 2)

---

## 1. Latar Belakang & Tujuan

Dokumen regulasi dan Standar Operasional Prosedur (SOP) industri kelapa sawit umumnya berisi ratusan halaman teks yang padat, sehingga pencarian aturan atau kebijakan tertentu secara manual tidak efisien.

Proyek ini membangun **Asisten Pencarian Kebijakan dan SOP Industri Kelapa Sawit** berbasis **Semantic Search** untuk menemukan paragraf paling relevan berdasarkan makna pertanyaan pengguna—termasuk pertanyaan parafrasa maupun lintas bahasa (Indonesia–Inggris)—lengkap dengan rujukan nama dokumen dan nomor halaman.

---

## 2. Pembagian Tugas Tim (Kelompok 2)

| Anggota | Modul | Tanggung Jawab | Status |
| :--- | :--- | :--- | :--- |
| **Rizq** | Data Processing | Ekstraksi PDF, pembersihan noise, dan text chunking | ✅ Selesai |
| **Akmal** | Semantic Search | Pemilihan model embedding, indeks vektor, pencarian semantik, dan evaluasi teknis | ✅ Selesai |
| **Nayla** | Antarmuka & Integrasi | UI Streamlit/Gradio dan penampilan sumber dokumen & halaman | ⏳ Tahap Selanjutnya |

---

## 3. Sumber Korpus Data

Tiga file PDF sumber diproses menjadi **903 chunks** dari total **362 halaman**:

| File | Kategori | Halaman | Chunks |
| :--- | :--- | :---: | :---: |
| `Sustainability-Report-AAL-2025-1.pdf` | Kebijakan Internal Korporasi — PT Astra Agro Lestari Tbk (bilingual ID–EN) | 15 | 90 |
| `SKKNI 2019-237.pdf` | Standar Operasional Teknis — SKKNI Perkebunan Kelapa Sawit Berkelanjutan | 319 | 720 |
| `Permentan_05-2025.pdf` | Regulasi Eksternal Pemerintah — Permentan Pengembangan SDM & Peremajaan Sawit | 28 | 93 |
| **Total** | | **362** | **903** |

File PDF asli disimpan lokal dan **tidak di-commit** ke GitHub. Output chunking (`output/processed_chunks.json`) sudah tersedia di repositori agar modul Semantic Search dan UI dapat langsung dijalankan.

---

## 4. Struktur Direktori Proyek

```text
asisten-pencarian-kebijakan-sawit/
├── .gitignore
├── README.md
├── requirements.txt
├── data/
│   ├── .gitkeep                 # Placeholder folder data
│   └── eval_queries.json        # 18 kueri uji ground-truth lintas 3 dokumen
├── output/
│   ├── processed_chunks.json    # Hasil ekstraksi & chunking (903 chunks)
│   ├── chunk_embeddings.npy     # Matriks vektor embedding (dihasilkan oleh build_index.py)
│   ├── index_meta.json          # Metadata model & statistik indeks
│   ├── evaluation_report.json   # Hasil evaluasi teknis lengkap (JSON)
│   └── evaluation_report.md     # Tabel hasil evaluasi siap pakai untuk Laporan Eksekutif
└── src/
    ├── config.py                # Konfigurasi terpusat (Data Processing, NLP, Evaluasi)
    ├── data_processing.py       # Pipeline ekstraksi PDF, pembersihan noise, dan chunking (Rizq)
    ├── build_index.py           # Pembuatan indeks vektor embedding offline (Akmal)
    ├── semantic_search.py       # Modul inti Semantic Search + CLI (Akmal)
    └── evaluate.py              # Evaluasi Semantic Search vs Baseline TF-IDF (Akmal)
```

---

## 5. Panduan Instalasi & Cara Menjalankan

### 5.1 Prasyarat
- Python 3.10 atau lebih baru
- Koneksi internet (hanya saat pertama kali mengunduh model `intfloat/multilingual-e5-small` dari Hugging Face)

### 5.2 Langkah Instalasi

```powershell
# 1. Clone repositori
git clone https://github.com/<username>/asisten-pencarian-kebijakan-sawit.git
cd asisten-pencarian-kebijakan-sawit

# 2. Buat & aktifkan virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Instal dependensi
pip install -r requirements.txt
```

### 5.3 Membangun Indeks Embedding (Modul Akmal)

Jalankan perintah berikut **satu kali** untuk mengubah 903 chunk menjadi vektor embedding ter-normalisasi L2:

```powershell
python src/build_index.py
```

Output yang dihasilkan:
- `output/chunk_embeddings.npy` (matriks `float32` berukuran `903 x 384`, ~1,3 MB)
- `output/index_meta.json` (informasi model dan statistik korpus)

### 5.4 Menguji Pencarian Semantik lewat Terminal (CLI)

```powershell
# Uji satu pertanyaan langsung
python src/semantic_search.py --query "Berapa batas maksimal luas lahan peremajaan sawit per orang?" --top-k 5

# Mode interaktif
python src/semantic_search.py
```

### 5.5 Menjalankan Evaluasi Teknis (Bahan Laporan Eksekutif)

```powershell
python src/evaluate.py
```

Skrip ini membandingkan **Semantic Search** dengan **Baseline TF-IDF** pada 18 kueri uji (`data/eval_queries.json`) menggunakan metrik **Recall@1, Recall@3, Recall@5, MRR@5, Akurasi Dokumen@1, dan Latensi (ms)**, lalu menyimpan tabel hasilnya ke `output/evaluation_report.md`.

---

## 6. Panduan Integrasi untuk Antarmuka UI (Modul Nayla)

Modul `src/semantic_search.py` dirancang agar langsung siap dipanggil dari **Streamlit** atau **Gradio**:

```python
import streamlit as st
from src.semantic_search import SemanticSearcher

@st.cache_resource
def load_searcher():
    return SemanticSearcher()

searcher = load_searcher()

# Daftar filter untuk dropdown UI
categories = ["Semua Kategori"] + searcher.get_categories()
documents = ["Semua Dokumen"] + searcher.get_documents()

# Menjalankan pencarian
results = searcher.search(
    query="Bagaimana cara melaporkan pelanggaran melalui WBS di Astra Agro?",
    top_k=5,
    category=None,           # opsional
    doc_name=None,           # opsional
    min_score=0.0,           # opsional (rentang 0.0 - 1.0)
    deduplicate_pages=True,  # opsional: cegah duplikasi halaman ID/EN pada Sustainability Report
)

# Setiap elemen `results` adalah dict dengan kunci:
# rank, score, score_pct, chunk_id, doc_name, category, page_number, chunk_text
```

---

## 7. Teknologi yang Digunakan

- **Python 3.10+**
- **pypdf & tqdm** — Ekstraksi teks PDF & progress bar (Rizq)
- **sentence-transformers (`intfloat/multilingual-e5-small`)** — Pre-trained multilingual text embedding (Akmal)
- **NumPy** — Penyimpanan vektor & komputasi Cosine Similarity cepat (Akmal)
- **scikit-learn** — Baseline TF-IDF untuk evaluasi teknis komparatif (Akmal)
