
"""
Jalankan dari folder root proyek:
    streamlit run app.py
"""

import html
import os
import re

import streamlit as st

from src.semantic_search import SemanticSearcher

# KONFIGURASI HALAMAN

st.set_page_config(
    page_title="Asisten Pencarian Kebijakan Sawit",
    page_icon="🌴",
    layout="centered",
)

EXAMPLES = [
    (
        "Batas luas lahan peremajaan",
        "Berapa batas maksimal luas lahan per orang untuk program peremajaan perkebunan kelapa sawit?",
    ),
    (
        "Lapor pelanggaran lewat WBS",
        "Bagaimana cara melaporkan dugaan pelanggaran melalui saluran Whistleblowing System di Astra Agro?",
    ),
    (
        "Pembukaan lahan tanpa bakar",
        "Bagaimana aturan pembukaan lahan budidaya kelapa sawit tanpa membakar atau zero burning?",
    ),
    (
        "Angka Kerapatan Panen",
        "Bagaimana cara menghitung Angka Kerapatan Panen dan taksasi produksi harian sebelum panen TBS?",
    ),
]

# MEMUAT SEARCH ENGINE

@st.cache_resource(show_spinner="Memuat mesin pencarian...")
def load_searcher(encoder_type):
    if encoder_type == "onnx":
        from src.onnx_encoder import ONNXQueryEncoder

        encoder = ONNXQueryEncoder()
        return SemanticSearcher(encoder=encoder)

    if encoder_type == "torch":
        return SemanticSearcher()

    raise ValueError(
        "ENCODER_TYPE harus bernilai 'onnx' atau 'torch'."
    )


def get_searcher():
    encoder_type = os.getenv("ENCODER_TYPE", "onnx").lower()

    try:
        return load_searcher(encoder_type), encoder_type

    except Exception as e:
        st.error(
            f"Gagal memuat mesin pencarian {encoder_type.upper()}: {e}"
        )
        st.info(
            "Periksa dependensi, konfigurasi encoder, dan ketersediaan file model."
        )
        st.stop()

# HIGHLIGHT KATA KUNCI

def highlight(text, query):
    """Escape HTML dan sorot kata kunci pertanyaan."""
    safe_text = html.escape(text)

    words = {
        word
        for word in re.findall(r"[A-Za-z0-9]+", query.lower())
        if len(word) > 3
    }

    if not words:
        return safe_text

    pattern = re.compile(
        "(" + "|".join(
            re.escape(word)
            for word in sorted(words, key=len, reverse=True)
        ) + ")",
        re.IGNORECASE,
    )

    return pattern.sub(r"<mark>\1</mark>", safe_text)

# FUNGSI INTERAKSI

def use_example(text):
    st.session_state["query_input"] = text
    st.session_state["last_query"] = text


def submit_query():
    st.session_state["last_query"] = (
        st.session_state.get("query_input", "").strip()
    )

# MEMUAT MESIN PENCARIAN

searcher, engine = get_searcher()

ENGINE_LABEL = {
    "torch": "Semantic Search (PyTorch)",
    "onnx": "Semantic Search (ONNX)",
}

# SIDEBAR: FILTER PENCARIAN

with st.sidebar:
    st.header("Filter Pencarian")

    selected_category = st.selectbox(
        "Kategori Dokumen",
        ["Semua Kategori"] + searcher.get_categories(),
    )

    selected_document = st.selectbox(
        "Sumber Dokumen",
        ["Semua Dokumen"] + searcher.get_documents(),
    )

    top_k = st.selectbox(
        "Jumlah Hasil",
        [3, 5, 10],
        index=0,
    )

    min_score = st.slider(
        "Skor Kemiripan Minimum",
        min_value=0.0,
        max_value=1.0,
        value=0.0,
        step=0.05,
    )

    st.caption(
        "Hasil dengan skor di bawah nilai minimum tidak akan ditampilkan. "
        "Gunakan 0.0 untuk menampilkan semua hasil."
    )

    stats = searcher.get_stats()

    st.divider()

    st.caption(f"Mesin: {ENGINE_LABEL[engine]}")
    st.caption(
        f"{stats['num_chunks']} potongan teks "
        f"dari {stats['num_documents']} dokumen"
    )

# HEADER DAN INPUT PENCARIAN

st.title("Asisten Pencarian Kebijakan Sawit")

st.write(
    "Temukan informasi dari dokumen kebijakan, peraturan, dan standar "
    "operasional industri kelapa sawit. Sistem akan menampilkan bagian "
    "dokumen yang paling relevan beserta sumber dan halaman informasinya."
)

with st.form("search_form", border=False):
    st.text_input(
        "Pertanyaan",
        key="query_input",
        placeholder=(
            "Contoh: Bagaimana prosedur peremajaan perkebunan kelapa sawit?"
        ),
    )

    st.form_submit_button(
        "🔍 Cari Informasi",
        type="primary",
        use_container_width=True,
        on_click=submit_query,
    )

# CONTOH PERTANYAAN

st.caption("Belum tahu mau mencari apa? Coba salah satu contoh:")

cols = st.columns(2)

for i, (label, full_text) in enumerate(EXAMPLES):
    cols[i % 2].button(
        label,
        key=f"example_{i}",
        help=full_text,
        on_click=use_example,
        args=(full_text,),
        use_container_width=True,
    )

# HASIL PENCARIAN

query = st.session_state.get("last_query", "")

if "last_query" in st.session_state and not query:
    st.warning("Masukkan pertanyaan terlebih dahulu.")

elif query:
    st.divider()

    try:
        with st.spinner("Sedang mencari informasi..."):
            results = searcher.search(
                query=query,
                top_k=top_k,
                category=(
                    None
                    if selected_category == "Semua Kategori"
                    else selected_category
                ),
                doc_name=(
                    None
                    if selected_document == "Semua Dokumen"
                    else selected_document
                ),
                min_score=min_score,
                deduplicate_pages=True,
            )

        if not results:
            st.info(
                "Tidak ditemukan informasi yang sesuai. "
                "Coba gunakan kata kunci lain atau sesuaikan filter pencarian."
            )

        else:
            st.subheader(f"{len(results)} Hasil Pencarian")

            st.caption(f"Pertanyaan: \"{query}\"")

            for result in results:
                with st.container(border=True):

                    st.markdown(
                        f"**Hasil #{result['rank']} · "
                        f"{result['doc_name']}**"
                    )

                    st.caption(
                        f"Kategori: {result['category']} · "
                        f"Halaman PDF: {result['page_number']}"
                    )

                    st.progress(
                        min(max(float(result["score"]), 0.0), 1.0)
                    )

                    st.caption(
                        f"Skor kemiripan: {result['score']:.3f}"
                    )

                    st.markdown("**Isi Informasi:**")

                    st.markdown(
                        highlight(result["chunk_text"], query),
                        unsafe_allow_html=True,
                    )

            st.caption(
                "Nomor halaman mengikuti urutan halaman pada file PDF, "
                "bukan nomor cetak di dokumen. Skor kemiripan merupakan "
                "ukuran kedekatan antara pertanyaan dan isi dokumen, "
                "bukan persentase kebenaran jawaban."
            )

    except Exception as e:
        st.error(f"Terjadi kesalahan saat pencarian: {e}")


# FOOTER

st.divider()

st.markdown(
    """
    <div style="text-align: center; padding: 12px 0;">
        <strong>🌴 Asisten Pencarian Kebijakan Sawit</strong>
        <p style="font-size: 13px; margin-bottom: 4px;">
            Sistem pencarian semantik untuk membantu menemukan informasi
            dalam dokumen kebijakan, peraturan, dan standar operasional
            industri kelapa sawit.
        </p>
        <p style="font-size: 12px; color: gray; margin-bottom: 0;">
            Dikembangkan oleh Kelompok 2 · Berbasis Python, Streamlit,
            dan Multilingual-E5
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)
