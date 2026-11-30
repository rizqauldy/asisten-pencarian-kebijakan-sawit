import streamlit as st

from src.semantic_search import SemanticSearcher
from src.onnx_encoder import ONNXQueryEncoder



# KONFIGURASI HALAMAN

st.set_page_config(
    page_title="Asisten Pencarian Kebijakan Sawit",
    page_icon="🌴",
    layout="wide"
)

# MEMUAT SEARCH ENGINE

@st.cache_resource
def load_searcher():
    encoder = ONNXQueryEncoder()
    return SemanticSearcher(encoder=encoder)


# HEADER

st.title("Asisten Pencarian Kebijakan Sawit")

st.write(
    "Temukan informasi dari dokumen kebijakan, "
    "peraturan, dan standar operasional terkait industri kelapa sawit."
)

st.divider()

# MEMUAT DATA
try:
    searcher = load_searcher()

    categories = ["Semua Kategori"] + searcher.get_categories()
    documents = ["Semua Dokumen"] + searcher.get_documents()

except Exception as e:
    st.error(f"Gagal memuat sistem pencarian: {e}")
    st.stop()


# FILTER PENCARIAN
st.subheader("Pencarian Dokumen")
col1, col2 = st.columns(2)

with col1:
    selected_category = st.selectbox(
        "Kategori Dokumen",
        categories
    )

with col2:
    selected_document = st.selectbox(
        "Sumber Dokumen",
        documents
    )

query = st.text_input(
    "Masukkan pertanyaan",
    placeholder="Contoh: Bagaimana prosedur peremajaan perkebunan kelapa sawit?"
)

col3, col4 = st.columns(2)

with col3:
    top_k = st.selectbox(
        "Jumlah hasil pencarian",
        [3, 5, 10],
        index=1
    )

with col4:
    min_score = st.slider(
        "Batas minimal skor kemiripan",
        min_value=0.0,
        max_value=1.0,
        value=0.0,
        step=0.05
    )

search_button = st.button(
    "🔍 Cari Informasi",
    type="primary",
    use_container_width=True
)

# PROSES PENCARIAN

if search_button:

    if not query.strip():
        st.warning("Masukkan pertanyaan terlebih dahulu.")

    else:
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
                    deduplicate_pages=True
                )

            st.divider()
            st.subheader("Hasil Pencarian")

            if not results:
                st.info(
                    "Tidak ditemukan informasi yang sesuai. "
                    "Coba gunakan kata kunci atau pertanyaan lain."
                )

            else:
                st.success(
                    f"Ditemukan {len(results)} hasil yang relevan."
                )

                for result in results:

                    with st.container(border=True):

                        st.markdown(
                            f"### Hasil #{result['rank']}"
                        )

                        st.progress(
                            min(max(float(result["score"]), 0.0), 1.0)
                        )

                        st.caption(
                            f"Skor kemiripan: {result['score_pct']:.1f}%"
                        )

                        st.markdown(
                            f"**Dokumen:** {result['doc_name']}"
                        )

                        st.markdown(
                            f"**Kategori:** {result['category']}"
                        )

                        st.markdown(
                            f"**Halaman:** {result['page_number']}"
                        )

                        st.markdown("**Isi informasi:**")

                        st.write(result["chunk_text"])

        except Exception as e:
            st.error(f"Terjadi kesalahan saat pencarian: {e}")


# FOOTER
st.divider()

st.caption(
    "Asisten Pencarian Kebijakan Internal | "
    "Kelompok 2"
)
