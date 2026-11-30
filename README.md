# Asisten Pencarian Kebijakan dan SOP Industri Kelapa Sawit

**Enterprise Knowledge Assistant** — PjBL Mata Kuliah Natural Language Processing (Kelompok 2)

---

## 1. Latar Belakang & Tujuan

Dokumen regulasi dan Standar Operasional Prosedur (SOP) industri kelapa sawit umumnya terdiri dari ratusan halaman teks yang padat. Kondisi tersebut membuat proses pencarian informasi atau kebijakan tertentu secara manual menjadi kurang efisien.

Proyek ini membangun Asisten Pencarian Kebijakan dan SOP Industri Kelapa Sawit berbasis Semantic Search untuk menemukan informasi yang relevan berdasarkan makna pertanyaan pengguna, bukan hanya kecocokan kata kunci. Sistem dirancang agar dapat menangani pertanyaan dengan variasi kalimat maupun bahasa, serta menampilkan sumber dokumen dan nomor halaman sebagai rujukan informasi.

Pengembangan sistem dibagi menjadi tiga modul utama:

Data Processing: Ekstraksi, pembersihan, dan pemecahan teks dokumen PDF menjadi beberapa bagian (chunks).

Semantic Search: Pembuatan embedding, pembangunan indeks vektor, pencarian semantik, dan evaluasi hasil pencarian.

Antarmuka dan Integrasi: Pengembangan antarmuka pencarian menggunakan Streamlit dan integrasi modul Semantic Search dengan encoder ONNX.

---

## 2. Pembagian Tugas Tim (Kelompok 2)

| Anggota | Modul | Tanggung Jawab | Status |
| :--- | :--- | :--- | :--- |
| **Rizq** | Data Processing | Ekstraksi PDF, pembersihan noise, dan text chunking | ✅ Selesai |
| **Akmal** | Semantic Search | Pemilihan model embedding, indeks vektor, pencarian semantik, dan evaluasi teknis | ✅ Selesai |
| **Nayla** | Antarmuka & Integrasi | UI Streamlit/Gradio dan penampilan sumber dokumen & halaman | ✅ Selesai |

---

## 3. Sumber Korpus Data

Tiga file PDF sumber diproses menjadi **903 chunks** dari total **362 halaman**:

| File | Kategori | Halaman | Chunks |
| :--- | :--- | :---: | :---: |
| `Sustainability-Report-AAL-2025-1.pdf` | Kebijakan Internal Korporasi — PT Astra Agro Lestari Tbk (bilingual ID–EN) | 15 | 90 |
| `SKKNI 2019-237.pdf` | Standar Operasional Teknis — SKKNI Perkebunan Kelapa Sawit Berkelanjutan | 319 | 720 |
| `Permentan_05-2025.pdf` | Regulasi Eksternal Pemerintah — Permentan Pengembangan SDM & Peremajaan Sawit | 28 | 93 |
| **Total** | | **362** | **903** |

File PDF asli disimpan lokal dan **tidak di-commit** ke GitHub. Output chunking (`output/processed_chunks.json`) sudah tersedia di repositori agar anggota tim dapat langsung melanjutkan ke modul Semantic Search dan antarmuka tanpa perlu file PDF asli.

---

## 4. Struktur Direktori Proyek

```text
asisten-pencarian-kebijakan-sawit/
├── .gitattributes                # Konfigurasi Git LFS untuk model ONNX
├── .gitignore                    # Mengatur file dan folder yang diabaikan Git
├── README.md                     
├── requirements.txt              # Daftar dependensi Python
├── app.py                        # Antarmuka pencarian berbasis Streamlit (Nayla)
│
├── data/
│   ├── .gitkeep                  # Placeholder folder data
│   └── eval_queries.json         # 18 kueri uji ground-truth lintas 3 dokumen
│
├── models/
│   └── e5-onnx/
│       ├── model.onnx            # Model embedding ONNX (Nayla
│       └── tokenizer.json        # Tokenizer model multilingual-e5-small (Nayla)
│
├── output/
│   ├── processed_chunks.json     # Hasil ekstraksi dan chunking, 903 chunks
│   ├── chunk_embeddings.npy      # Matriks vektor embedding (dihasilkan oleh build_index.py)
│   ├── index_meta.json           # Metadata model & statistik indeks
│   ├── evaluation_report.json    # Hasil evaluasi teknis lengkap (JSON)
│   └── evaluation_report.md      # Tabel hasil evaluasi siap pakai untuk Laporan Eksekutif
│
└── src/
    ├── config.py                 # Konfigurasi terpusat (Data Processing, NLP, Evaluasi)
    ├── data_processing.py        # Pipeline ekstraksi PDF, pembersihan noise, dan chunking (Rizq)
    ├── build_index.py            # Pembuatan indeks vektor embedding offline (Akmal)
    ├── semantic_search.py        # Modul inti Semantic Search + CLI (Akmal)
    ├── evaluate.py               # Evaluasi Semantic Search vs Baseline TF-IDF (Akmal)
    └── onnx_encoder.py           # Encoder ONNX alternatif untuk integrasi aplikasi (Nayla)
```

---

## 5. Panduan Instalasi & Cara Menjalankan

### 5.1 Prasyarat
- Python 3.10 atau lebih baru
- pip (biasa sudah terinstal bersama Python).
- Koneksi internet (hanya saat pertama kali mengunduh model `intfloat/multilingual-e5-small` dari Hugging Face)

### 5.2 Langkah Instalasi

```powershell
# 1. Clone repositori
git clone https://github.com/rizqauldy/asisten-pencarian-kebijakan-sawit.git
cd asisten-pencarian-kebijakan-sawit

# 2. Buat & aktifkan virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Instal dependensi
pip install -r requirements.txt
```

### 5.3 Menjalankan Data Processing (Modul Rizq)
Jika ingin memproses ulang dokumen PDF, letakkan file PDF sumber pada direktori yang sesuai dengan konfigurasi proyek, kemudian jalankan:
```powershell
python src/data_processing.py
```
Hasil akan disimpan di:
```
output/processed_chunks.json
```

Setiap chunk dalam JSON berisi skema berikut:
```json
{
  "chunk_id": "Sustainability-Report-AAL-2025-1.pdf_1_0",
  "doc_name": "Sustainability-Report-AAL-2025-1.pdf",
  "category": "Kebijakan Internal Korporasi",
  "page_number": 1,
  "chunk_text": "Tata Kelola Keberlanjutan Sustainability Governance..."
}
```

File JSON ini siap dikonsumsi oleh modul **Semantic Search** (tugas Akmal) untuk pembuatan *embedding* dan pencarian paragraf relevan.

---

### 5.4 Membangun Indeks Embedding (Modul Akmal)

Jalankan perintah berikut **satu kali** untuk mengubah 903 chunk menjadi vektor embedding ter-normalisasi L2:

```powershell
python src/build_index.py
```

Output yang dihasilkan:
- `output/chunk_embeddings.npy` (matriks `float32` berukuran `903 x 384`, ~1,3 MB)
- `output/index_meta.json` (informasi model dan statistik korpus)

### 5.5 Menguji Pencarian Semantik lewat Terminal (CLI)

```powershell
# Uji satu pertanyaan langsung
python src/semantic_search.py --query "Berapa batas maksimal luas lahan peremajaan sawit per orang?" --top-k 5

# Mode interaktif
python src/semantic_search.py
```

### 5.6 Menjalankan Evaluasi Teknis (Bahan Laporan Eksekutif)

```powershell
python src/evaluate.py
```

Skrip ini membandingkan **Semantic Search** dengan **Baseline TF-IDF** pada 18 kueri uji (`data/eval_queries.json`) menggunakan metrik:

Recall@1, Recall@3, dan Recall@5 — Mengukur kemampuan sistem menemukan dokumen relevan pada peringkat tertentu.

MRR@5 — Mengukur posisi hasil relevan pertama dalam lima hasil teratas.

Dokumen@1 Accuracy — Mengukur ketepatan dokumen pada hasil peringkat pertama.

Latency (ms) — Mengukur waktu yang dibutuhkan sistem untuk melakukan pencarian.

Hasil evaluasi disimpan dalam:
output/evaluation_report.json
output/evaluation_report.md

### 5.7 Menjalankan Aplikasi Antarmuka (Modul Nayla)

### 5.7 Menjalankan Aplikasi Antarmuka (Modul Nayla)

Aplikasi menggunakan **Streamlit** sebagai antarmuka pencarian dan mendukung dua pilihan encoder, yaitu PyTorch dan ONNX.

Untuk menjalankan aplikasi, gunakan perintah:

```bash
streamlit run app.py
```

Aplikasi mendukung dua pilihan encoder:
- **PyTorch:** Menggunakan Sentence Transformers sebagai encoder default.
- **ONNX:** Menggunakan ONNX Runtime sebagai alternatif encoder.

Penggunaan ONNX memerlukan dependensi tambahan dari `requirements-onnx.txt` serta file model yang tersedia di direktori `models/e5-onnx/`.

**Catatan:** Pemilihan encoder mengikuti konfigurasi `ENCODER_TYPE` pada environment. Jika tidak ditentukan, aplikasi menggunakan PyTorch sebagai default.

---

## 7. Teknologi yang Digunakan

- **Python 3.10+**
- **pypdf & tqdm** — Ekstraksi teks PDF & progress bar (Rizq)
- **sentence-transformers (`intfloat/multilingual-e5-small`)** — Pre-trained multilingual text embedding (Akmal)
- **NumPy** — Penyimpanan vektor & komputasi Cosine Similarity cepat (Akmal)
- **scikit-learn** — Baseline TF-IDF untuk evaluasi teknis komparatif (Akmal)
- **ONNX Runtime** — Alternatif eksekusi model embedding tanpa PyTorch (Nayla).
- **Tokenizers** — Tokenisasi teks untuk encoder ONNX (Nayla).
- **Streamlit** — Pengembangan antarmuka aplikasi (Nayla).
- **Git LFS** — Pengelolaan file model ONNX berukuran besar.
