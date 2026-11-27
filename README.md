# Asisten Pencarian Kebijakan dan SOP Industri Kelapa Sawit

**Enterprise Knowledge Assistant** — PjBL Mata Kuliah Natural Language Processing (Kelompok 2)

---

## 1. Latar Belakang & Tujuan

Dokumen regulasi dan Standar Operasional Prosedur (SOP) industri kelapa sawit umumnya berisi ratusan halaman teks yang padat, sehingga pencarian aturan atau kebijakan tertentu dilakukan secara manual dan tidak efisien.

Proyek ini membangun **Asisten Pencarian Kebijakan dan SOP Industri Kelapa Sawit** yang memanfaatkan pendekatan **Semantic Search** untuk memungkinkan pencarian paragraf relevan berdasarkan arti (makna), bukan hanya kecocokan kata kunci. Output awal adalah pipeline **Data Processing** yang mengekstrak, membersihkan, dan memecah teks PDF menjadi siap digunakan untuk pembuatan *embedding* dan pencarian semantik.

---

## 2. Pembagian Tugas Tim (Kelompok 2)

| Anggota | Modul | Tanggung Jawab | Status |
|---------|-------|----------------|--------|
| **Rizq** | Data Processing | Ekstraksi PDF, pembersihan noise, dan text chunking | ✅ Selesai |
| **Akmal** | Semantic Search | Embeddings dan pencarian paragraf relevan | ⏳ Tahap Selanjutnya |
| **Nayla** | Antarmuka & Integrasi | UI Streamlit/Gradio dan penampilan sumber/halaman | ⏳ Tahap Selanjutnya |

---

## 3. Sumber Korpus Data

Tiga file PDF sumber diproses menjadi **903 chunks** dari total **362 halaman**:

| File | Kategori | Halaman | Chunks |
|------|----------|---------|--------|
| `Sustainability-Report-AAL-2025-1.pdf` | Kebijakan Internal Korporasi — PT Astra Agro Lestari Tbk | 15 | 90 |
| `SKKNI 2019-237.pdf` | Standar Operasional Teknis — SKKNI Perkebunan Kelapa Sawit Berkelanjutan | 319 | 720 |
| `Permentan_05-2025.pdf` | Regulasi Eksternal Pemerintah — Permentan Pengembangan SDM & Peremajaan Sawit | 28 | 93 |
| **Total** | | **362** | **903** |

File PDF asli disimpan di drive lokal (`E:\`) dan **tidak di-commit** ke GitHub (binary, besar). Output chunking (`output/processed_chunks.json`) sudah tersedia di repositori agar anggota tim dapat langsung melanjutkan ke modul Semantic Search tanpa perlu file PDF asli.

---

## 4. Struktur Direktori Proyek

```
asisten-pencarian-kebijakan-sawit/
├── .gitignore
├── README.md
├── requirements.txt
├── data/
│   └── .gitkeep              # Placeholder agar folder data tetap tercatat di Git
├── output/
│   └── processed_chunks.json  # Hasil ekstraksi & chunking (903 chunks)
└── src/
    ├── config.py              # Konfigurasi terpusat (path, regex, parameter chunking)
    └── data_processing.py     # Pipeline ekstraksi PDF, pembersihan noise, dan chunking
```

---

## 5. Panduan Instalasi & Cara Menjalankan

### 5.1 Prasyarat
- Python 3.10 atau lebih baru
- `pip` (biasa sudah terinstal bersama Python)

### 5.2 Langkah Instalasi

```powershell
# 1. Clone repositori
git clone https://github.com/<username>/asisten-pencarian-kebijakan-sawit.git
cd asisten-pencarian-kebijakan-sawit

# 2. Buat virtual environment
python -m venv .venv

# 3. Aktifkan virtual environment (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# 4. Instal dependensi
pip install -r requirements.txt
```

### 5.3 Menjalankan Data Processing

```powershell
# Pastikan venv sudah diaktifkan, lalu jalankan:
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

## 6. Teknologi yang Digunakan

- **Python 3.10**
- **pypdf** — Ekstraksi teks dari PDF
- **tqdm** — Progress bar selama ekstraksi halaman
- **JSON** — Format output chunking

---

## 7. Lisensi

Proyek ini dikembangkan sebagai bagian dari tugas PjBL Mata Kuliah Natural Language Processing, Kelompok 2.