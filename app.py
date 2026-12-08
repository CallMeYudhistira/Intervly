"""Intervly — antarmuka web Streamlit. Jalankan dengan: streamlit run app.py"""

import matplotlib.pyplot as plt
import streamlit as st

from format_teks import ubah_himpunan_ke_teks
from pembaca_soal import baca_soal_pertidaksamaan
from penyelesaian import hitung_soal_pertidaksamaan
from visualisasi import buat_grafik_dan_garis_bilangan

st.set_page_config(page_title="Intervly", page_icon="📐")
st.title("📐 Intervly")
st.write("Penyelesaian Pertidaksamaan Linear & Harga Mutlak")
st.caption("Contoh: `3x - 2 >= 4` , `|x - 2| < 3` , `|2x + 1| >= 5`")

# Form membuat soal bisa dikirim dengan tombol atau Enter
with st.form("form_soal"):
    teks_soal = st.text_input("Masukkan pertidaksamaan")
    st.form_submit_button("Selesaikan")

if teks_soal.strip():
    try:
        data_soal = baca_soal_pertidaksamaan(teks_soal)
    except ValueError as galat:
        st.error(f"Input tidak valid: {galat}")
    else:
        himpunan, daftar_langkah = hitung_soal_pertidaksamaan(data_soal)

        st.subheader("Langkah Penyelesaian")
        st.code("\n".join(daftar_langkah), language=None)

        st.subheader("Himpunan Penyelesaian (HP)")
        st.code(ubah_himpunan_ke_teks(himpunan), language=None)

        st.subheader("Grafik & Garis Bilangan")
        gambar = buat_grafik_dan_garis_bilangan(data_soal, himpunan)
        st.pyplot(gambar)
        plt.close(gambar)
