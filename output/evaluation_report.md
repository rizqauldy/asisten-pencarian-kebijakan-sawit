# Laporan Evaluasi Teknis — Asisten Pencarian Kebijakan Sawit

## 1. Ringkasan Perbandingan Metrik (18 Kueri Uji Lintas 3 Dokumen)

| Metode | Recall@1 | Recall@3 | Recall@5 | MRR@5 | Akurasi Dokumen@1 | Rata-rata Latensi |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Semantic Search (intfloat/multilingual-e5-small)** | 61.1% | 72.2% | 77.8% | 0.6685 | 88.9% | 51.96 ms |
| **Baseline TF-IDF (Keyword)** | 88.9% | 94.4% | 94.4% | 0.9167 | 100.0% | 1.61 ms |

## 2. Detail Hasil per Kueri

Detail berikut berasal dari metode utama: **Semantic Search (intfloat/multilingual-e5-small)**.

| ID | Tipe | Target Dokumen (Hal.) | Rank Tepat | Top-1 Hasil (Hal., Skor) |
| :--- | :--- | :--- | :---: | :--- |
| Q01 | faktual | `Permentan_05-2025.pdf` (12) | #5 | `Permentan_05-2025.pdf` (Hal. 13, 0.8829) |
| Q02 | faktual | `Permentan_05-2025.pdf` (12) | Miss | `Permentan_05-2025.pdf` (Hal. 14, 0.9221) |
| Q03 | parafrasa | `Permentan_05-2025.pdf` (13) | Miss | `SKKNI 2019-237.pdf` (Hal. 9, 0.8897) |
| Q04 | faktual | `Permentan_05-2025.pdf` (22) | #1 | `Permentan_05-2025.pdf` (Hal. 22, 0.8925) |
| Q05 | faktual | `Permentan_05-2025.pdf` (7) | #1 | `Permentan_05-2025.pdf` (Hal. 7, 0.8811) |
| Q06 | faktual | `Permentan_05-2025.pdf` (24) | #1 | `Permentan_05-2025.pdf` (Hal. 24, 0.8595) |
| Q07 | faktual | `Sustainability-Report-AAL-2025-1.pdf` (10, 11) | #2 | `Sustainability-Report-AAL-2025-1.pdf` (Hal. 13, 0.9158) |
| Q08 | faktual | `Sustainability-Report-AAL-2025-1.pdf` (10) | #1 | `Sustainability-Report-AAL-2025-1.pdf` (Hal. 10, 0.8855) |
| Q09 | parafrasa | `Sustainability-Report-AAL-2025-1.pdf` (12) | #3 | `SKKNI 2019-237.pdf` (Hal. 15, 0.859) |
| Q10 | parafrasa | `Sustainability-Report-AAL-2025-1.pdf` (7, 9, 13) | #1 | `Sustainability-Report-AAL-2025-1.pdf` (Hal. 13, 0.8803) |
| Q11 | lintas_bahasa | `Sustainability-Report-AAL-2025-1.pdf` (15) | #1 | `Sustainability-Report-AAL-2025-1.pdf` (Hal. 15, 0.889) |
| Q12 | faktual | `Sustainability-Report-AAL-2025-1.pdf` (14) | #1 | `Sustainability-Report-AAL-2025-1.pdf` (Hal. 14, 0.8989) |
| Q13 | faktual | `SKKNI 2019-237.pdf` (38, 39, 40) | #1 | `SKKNI 2019-237.pdf` (Hal. 38, 0.9086) |
| Q14 | faktual | `SKKNI 2019-237.pdf` (63, 64, 65) | #1 | `SKKNI 2019-237.pdf` (Hal. 63, 0.9081) |
| Q15 | faktual | `SKKNI 2019-237.pdf` (81, 82, 83) | #1 | `SKKNI 2019-237.pdf` (Hal. 81, 0.8804) |
| Q16 | parafrasa | `SKKNI 2019-237.pdf` (69, 70, 71) | Miss | `SKKNI 2019-237.pdf` (Hal. 8, 0.8857) |
| Q17 | faktual | `SKKNI 2019-237.pdf` (9, 57) | #1 | `SKKNI 2019-237.pdf` (Hal. 9, 0.9023) |
| Q18 | parafrasa | `SKKNI 2019-237.pdf` (23, 24, 25) | Miss | `SKKNI 2019-237.pdf` (Hal. 225, 0.8924) |
