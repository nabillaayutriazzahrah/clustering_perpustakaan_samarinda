"""Aplikasi Streamlit: Clustering Perpustakaan Binaan Kota Samarinda (K-Means dan Agglomerative).

Jalankan dengan:  streamlit run app.py
"""
import streamlit as st

from core.ui import H_CLUSTER, HALAMAN, SUB_CLUSTER, SUB_KMEANS, ke_halaman, terapkan_gaya
from tahap import (t1_bisnis, t2_akuisisi, t3_pemahaman, t4_persiapan, t5a_kmeans, t5b_agglomerative,
                   t6_interpretasi)

st.set_page_config(
    page_title="Clustering Perpustakaan Binaan",
    layout="wide",
    initial_sidebar_state="expanded"
)
terapkan_gaya()


def _halaman_clustering():
    """Tahap 5 punya dua halaman terpisah: hanya satu metode yang tampil pada satu waktu."""
    (t5a_kmeans if st.session_state["sub5"] == SUB_KMEANS else t5b_agglomerative).render()


RENDER = dict(zip(HALAMAN, [t1_bisnis.render, t2_akuisisi.render, t3_pemahaman.render, t4_persiapan.render,
                            _halaman_clustering, t6_interpretasi.render]))

if st.session_state.get("halaman") not in HALAMAN:
    st.session_state["halaman"] = HALAMAN[0]
if st.session_state.get("sub5") not in SUB_CLUSTER:
    st.session_state["sub5"] = SUB_KMEANS

# Pilihan pengguna (kunci berawalan "p_") dipertahankan walau pindah halaman.
for _kunci in [k for k in st.session_state if str(k).startswith("p_")]:
    st.session_state[_kunci] = st.session_state[_kunci]


def mulai_ulang():
    for kunci in ["data", "prep", "km_hasil", "ag_hasil", "_acuan_sig", "_sig_k_km", "_sig_k_ag"]:
        st.session_state.pop(kunci, None)
    for kunci in [k for k in st.session_state if str(k).startswith("p_")]:
        del st.session_state[kunci]
    st.session_state["halaman"] = HALAMAN[0]
    st.session_state["sub5"] = SUB_KMEANS


def navigasi():
    """Menu sidebar dari tombol bergaya daftar (tanpa radio button). Tahap 5 punya submenu A dan B."""
    halaman, sub5 = st.session_state["halaman"], st.session_state["sub5"]
    st.markdown('<div class="nav-label">TAHAPAN</div>', unsafe_allow_html=True)
    for i, nama in enumerate(HALAMAN, start=1):
        if nama == H_CLUSTER:
            st.button(nama, key=f"navgrp_{'on_' if halaman == nama else ''}{i}", on_click=ke_halaman, args=(nama,))
            with st.container(key="nav_sub"):
                for huruf, sub in zip("ab", SUB_CLUSTER):
                    aktif = halaman == H_CLUSTER and sub5 == sub
                    st.button(sub, key=f"{'navon' if aktif else 'nav'}_{huruf}", on_click=ke_halaman, args=(sub,))
        else:
            st.button(nama, key=f"{'navon' if halaman == nama else 'nav'}_{i}", on_click=ke_halaman, args=(nama,))


with st.sidebar:
    st.markdown('<div class="brand">Clustering Perpustakaan Binaan</div>'
                '<div class="brand-sub">Kota Samarinda · K-Means dan Agglomerative</div>', unsafe_allow_html=True)
    navigasi()
    LANGKAH = [("Data dimuat", "data"), ("Data siap", "prep"), ("K-Means", "km_hasil"),
               ("Agglomerative", "ag_hasil")]
    selesai = [nama for nama, kunci in LANGKAH if kunci in st.session_state]
    st.progress(len(selesai) / len(LANGKAH), text=f"Langkah selesai: {len(selesai)} dari {len(LANGKAH)}")
    st.button("Mulai ulang dari awal", on_click=mulai_ulang)

st.session_state["_hitung_grafik"] = {}   # penghitung kunci grafik, diulang tiap tampilan
RENDER[st.session_state["halaman"]]()
