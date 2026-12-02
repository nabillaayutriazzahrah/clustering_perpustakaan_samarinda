"""Tahap 1 - Business Understanding: latar belakang, tujuan, manfaat, dan dampak."""
import pandas as pd
import streamlit as st

from core import ui


def render():
    ui.judul("1. Business Understanding",
             "Tahap ini menjelaskan masalah yang ingin dijawab. Pemahaman ini menjadi dasar semua tahap "
             "berikutnya, sehingga hasil clustering nanti benar-benar berguna bagi Dinas.")

    data = st.session_state.get("data")
    sebut_data = f" ({len(data['df']):,} lembaga)" if data else ""

    st.subheader("Latar belakang masalah")
    st.write(
        "Dinas Perpustakaan dan Kearsipan Kota Samarinda membina perpustakaan sekolah, perpustakaan kelurahan "
        "dan kecamatan, serta Taman Bacaan Masyarakat (TBM). Jumlah petugas pembinaan terbatas, sedangkan "
        "kondisi setiap perpustakaan berbeda-beda: jumlah ruangan, status gedung, akreditasi, dan jumlah kunjungan.")
    ui.catatan("**Masalahnya:** kondisi perpustakaan binaan belum dikelompokkan, sehingga belum ada dasar yang jelas "
               "untuk menentukan perpustakaan mana yang perlu dibina lebih dulu.")

    st.subheader("Apa itu clustering?")
    st.write(
        "Clustering adalah cara mengelompokkan data berdasarkan kemiripannya, tanpa ada kelompok yang ditentukan "
        "lebih dulu. Seperti merapikan buku di rak: buku yang mirip diletakkan berdekatan. Di sini, perpustakaan "
        "yang kondisinya mirip dikelompokkan bersama.")

    st.subheader("Tujuan clustering")
    st.markdown(
        "1. Mengelompokkan perpustakaan binaan menjadi beberapa kelompok kondisi berdasarkan data yang ada "
        "(jumlah ruangan, status gedung, akreditasi sekolah, akreditasi perpustakaan, dan rata-rata kunjungan).\n"
        "2. Mencoba dua metode pengelompokan, yaitu **K-Means** dan **Agglomerative**, lalu membandingkan hasilnya.\n"
        "3. Menyediakan dasar yang jelas untuk menentukan prioritas pembinaan.")

    st.subheader("Manfaat")
    manfaat = pd.DataFrame({
        "Untuk": ["Dinas Perpustakaan dan Kearsipan", "Petugas pembinaan", "Tim EPD (pembuat website)",
                  "Pengelola perpustakaan"],
        "Manfaat": [
            "Memiliki dasar berbasis data untuk menentukan prioritas pembinaan.",
            "Waktu dan tenaga yang terbatas bisa diarahkan ke perpustakaan yang lebih membutuhkan.",
            "Mendapat tabel hasil (Excel/CSV) berisi kelompok dan status tiap perpustakaan, siap dipakai di website.",
            "Mengetahui posisi kondisi perpustakaannya dibandingkan perpustakaan lain."],
    })
    ui.tabel(manfaat)

    st.subheader("Dampak yang diharapkan")
    st.markdown(
        "- Pembinaan menjadi lebih terarah karena perpustakaan yang kondisinya paling tertinggal bisa didahulukan.\n"
        "- Perpustakaan yang sudah baik tidak perlu pembinaan khusus, cukup dipantau.\n"
        "- Keputusan pembinaan memiliki dasar data yang bisa ditelusuri kembali.")
    ui.catatan("**Batasan:** hasil clustering bersifat relatif, yaitu membandingkan perpustakaan satu dengan yang lain "
               f"pada data yang diolah{sebut_data}. Hasil ini bukan standar resmi dan tidak menggantikan "
               "peninjauan langsung ke lapangan.")

    ui.tombol_lanjut("Lanjut ke Tahap 2: Data Acquisition", "2. Data Acquisition")
