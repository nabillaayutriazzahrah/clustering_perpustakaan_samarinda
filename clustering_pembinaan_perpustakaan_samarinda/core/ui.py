"""Penolong tampilan & penyimpanan status (session_state) yang dipakai semua tahap."""
import hashlib
import html
import re

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import atribut as A
from . import clustering as _C
from . import istilah
from .clustering import WARNA, nama_status

# Enam tahap CRISP-DM. Tahap 5 punya dua submenu (halaman terpisah): A. K-Means dan B. Agglomerative.
H_CLUSTER = "5. Data Clustering"
SUB_KMEANS = "A. K-Means"
SUB_AGGLO = "B. Agglomerative"
SUB_CLUSTER = [SUB_KMEANS, SUB_AGGLO]
H_KMEANS = "5A. Data Clustering: K-Means"          # judul halaman
H_AGGLO = "5B. Data Clustering: Agglomerative"     # judul halaman
HALAMAN = [
    "1. Business Understanding",
    "2. Data Acquisition",
    "3. Data Understanding",
    "4. Data Preparation",
    H_CLUSTER,
    "6. Interpretation of Results",
]
JUMLAH_TAHAP = 6

# Warna antarmuka (konsisten di semua grafik)
BIRU = "#1e3a8a"
BIRU_MUDA = "#8FB0CF"
ABU = "#CFCDC8"
ORANYE = "#D98E4A"
TEKS = "#37352F"

# Hasil yang disimpan di session_state. Jika sebuah tahap diulang, hasil yang bergantung
# padanya dihapus agar tidak ada hasil lama yang tercampur dengan data baru.
TURUNAN = {
    "data": ["data", "prep", "km_hasil", "ag_hasil"],
    "prep": ["prep", "km_hasil", "ag_hasil"],
    "km_hasil": ["km_hasil"],
    "ag_hasil": ["ag_hasil"],
}


def hapus_hasil_mulai_dari(kunci):
    for k in TURUNAN[kunci]:
        st.session_state.pop(k, None)


def awal(kunci, nilai):
    """Isi nilai awal widget lewat session_state (tanpa parameter default pada widget)."""
    if kunci not in st.session_state:
        st.session_state[kunci] = nilai


def jaga_pilihan(kunci, awal, opsi, banyak=False):
    """Isi nilai awal widget dan pastikan nilai tersimpan masih ada di daftar pilihan saat ini."""
    awal_ok = [x for x in awal if x in opsi] if banyak else awal
    awal_nilai = st.session_state.setdefault(kunci, awal_ok)
    if banyak:
        st.session_state[kunci] = [x for x in awal_nilai if x in opsi]
    elif awal_nilai not in opsi:
        st.session_state[kunci] = awal


def ambil_klaster():
    """Hasil K-Means dan Agglomerative (None jika salah satu belum dijalankan). K tiap metode bisa berbeda."""
    km, ag = st.session_state.get("km_hasil"), st.session_state.get("ag_hasil")
    if not km or not ag:
        return None
    return {"k_km": km["k"], "k_ag": ag["k"], "km": km["label"], "agglo": ag["label"], "n_init": km["n_init"],
            "seed": km["seed"], "linkage": ag["linkage"]}


def koordinat_pca(prep):
    """Proyeksi 2 dimensi (hanya untuk grafik), dihitung sekali per data siap."""
    if "pca" not in prep:
        prep["pca"] = _C.proyeksi_2d(prep["X"], prep["nama_fitur"])
    return prep["pca"]


def ke_halaman(nama):
    """Pindah halaman. Nama submenu Tahap 5 (K-Means / Agglomerative) membuka Tahap 5 pada submenu itu."""
    if nama in (H_KMEANS, SUB_KMEANS):
        st.session_state["halaman"], st.session_state["sub5"] = H_CLUSTER, SUB_KMEANS
    elif nama in (H_AGGLO, SUB_AGGLO):
        st.session_state["halaman"], st.session_state["sub5"] = H_CLUSTER, SUB_AGGLO
    else:
        st.session_state["halaman"] = nama


def tombol_lanjut(label, halaman):
    """Tombol pindah halaman, diratakan ke kanan lewat CSS (kelas st-key-lanjut_...)."""
    st.button(label + "  →", key="lanjut_" + re.sub(r"\W+", "_", label), type="primary",
              on_click=ke_halaman, args=(halaman,))


# ---------- kompatibilitas versi Streamlit ----------
def _versi():
    bagian = []
    for x in st.__version__.split(".")[:2]:
        digit = "".join(ch for ch in x if ch.isdigit())
        bagian.append(int(digit) if digit else 0)
    return tuple(bagian)


def _lebar_penuh(fungsi, *args, **kwargs):
    """Streamlit >= 1.50 memakai width='stretch'; versi lama use_container_width=True."""
    baru, lama = {"width": "stretch"}, {"use_container_width": True}
    urutan = [baru, lama] if _versi() >= (1, 50) else [lama, baru]
    for opsi in urutan:
        try:
            return fungsi(*args, **opsi, **kwargs)
        except Exception:
            continue
    return fungsi(*args, **kwargs)


CSS = """
<style>
:root {--aksen:#1e3a8a; --aksen-muda:#EEF0F5; --teks:#2B2A27; --redup:#6B6A66; --garis:#E6E4DF;
       --latar:#F7F6F3; --hangat:#D98E4A;}
.block-container {max-width: 1180px; padding-top: 2.4rem; padding-bottom: 4rem;}
html, body, [class*="css"] {font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif;}
p, li {line-height: 1.7;}
h1, h2, h3, h4, h5 {color: var(--teks); font-weight: 650; letter-spacing: -0.01em;}
h2 {font-size: 1.85rem; margin-bottom: .2rem;}
h3 {font-size: 1.25rem; margin-top: 1.8rem;}
h5 {font-size: 1.04rem; margin-top: 1.4rem;}
hr {border-color: var(--garis); margin: 1.2rem 0;}

/* navigasi samping */
[data-testid="stSidebar"] {background: var(--latar); border-right: 1px solid var(--garis);}
.penanda {color: var(--redup); font-size: .82rem; letter-spacing: .04em; text-transform: uppercase;
          margin-bottom: -.5rem;}

/* kartu angka */
[data-testid="stMetric"] {background: #FFFFFF; border: 1px solid var(--garis); border-radius: 10px;
                          padding: 14px 16px;}
[data-testid="stMetricLabel"] {color: var(--redup);}
[data-testid="stMetricValue"] {font-size: 1.55rem;}

/* tab */
.stTabs [data-baseweb="tab-list"] {gap: 6px; flex-wrap: wrap; border-bottom: 2px solid #D6DEE8;}
.stTabs [data-baseweb="tab"] {padding: 10px 18px; background: #F1F0EC; border: 1px solid #DAD8D3;
                              border-bottom: none; border-radius: 8px 8px 0 0; height: auto;}
.stTabs [data-baseweb="tab"] p {font-size: 1.02rem; font-weight: 600; color: var(--teks);}
.stTabs [aria-selected="true"] {background: var(--aksen); border-color: var(--aksen);}
.stTabs [aria-selected="true"] p {color: #FFFFFF;}
.petunjuk-tab {font-size: .93rem; color: var(--teks); background: var(--aksen-muda); border-radius: 8px;
               padding: 8px 12px; margin: .6rem 0 .5rem;}
.judul-tab {font-size: 1.15rem; font-weight: 600; margin: .4rem 0 0;}
.sub-tab {color: var(--redup); margin: 0 0 .8rem;}

/* tombol */
.stButton > button, .stDownloadButton > button {border-radius: 8px; padding: .5rem 1.1rem; font-weight: 600;
                                                 transition: box-shadow .15s;}
.stButton > button:hover, .stDownloadButton > button:hover {box-shadow: 0 2px 8px rgba(47,93,138,.18);}

/* kotak catatan */
.callout {background: var(--latar); border-left: 3px solid var(--aksen); border-radius: 8px; padding: 12px 16px;
          margin: .4rem 0 1rem; color: var(--teks); line-height: 1.7;}
.callout.peringatan {border-left-color: var(--hangat); background: #FBF3EA;}
.callout.hasil {border-left-color: #3B8F6B; background: #EEF6F1;}

/* judul bagian di dalam halaman */
.langkah {display: flex; align-items: baseline; gap: 10px; margin: 2.4rem 0 .15rem;
          padding-top: 1.1rem; border-top: 1px solid var(--garis);}
.langkah-no {font-size: 1.05rem; font-weight: 650; color: var(--aksen);}
.langkah-judul {font-size: 1.3rem; font-weight: 650; color: var(--teks); letter-spacing: -0.01em;}
.langkah-ket {color: var(--redup); margin: 0 0 .9rem 0; font-size: .95rem;}

/* penjelasan singkat: tampil langsung, dua kolom */
.kartu-grid {display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin: .3rem 0 1rem;}
.kartu {background: #FFFFFF; border: 1px solid var(--garis); border-left: 3px solid var(--aksen);
        border-radius: 8px; padding: 10px 14px;}
.kartu-judul {font-size: .78rem; font-weight: 650; letter-spacing: .05em; text-transform: uppercase;
              color: var(--redup); margin-bottom: 3px;}
.kartu-teks {font-size: .93rem; color: var(--teks); line-height: 1.6;}
@media (max-width: 900px) {.kartu-grid {grid-template-columns: 1fr;}}

.status-blok {border-top: 1px solid var(--garis); padding: .7rem 0 .2rem;}
.status-blok p {margin: .15rem 0;}

/* tabel */
.tabel-wrap {overflow: auto; border: 1px solid var(--garis); border-radius: 10px; margin: .3rem 0 1rem;
             background: #FFFFFF;}
table.tabel-rapi {border-collapse: collapse; width: 100%; font-size: .86rem; color: var(--teks);}
table.tabel-rapi th {background: var(--latar); text-align: left; font-weight: 650; padding: 9px 10px;
                     border-bottom: 1px solid var(--garis); position: sticky; top: 0; z-index: 1;
                     vertical-align: bottom; line-height: 1.3;}
table.tabel-rapi td {padding: 7px 10px; border-bottom: 1px solid #F0EFED; vertical-align: middle;
                     line-height: 1.45;}
table.tabel-rapi tbody tr:nth-child(even) td {background: #FCFBF9;}
table.tabel-rapi td.angka, table.tabel-rapi th.angka {text-align: right; font-variant-numeric: tabular-nums;}
table.tabel-rapi td.angka {white-space: nowrap;}
table.tabel-rapi td.pendek {white-space: nowrap;}
table.tabel-rapi td.panjang {min-width: 200px;}
table.tabel-rapi tr:last-child td {border-bottom: none;}
table.tabel-rapi tbody tr.sorot td {background: var(--aksen-muda); font-weight: 650;}
</style>
"""


def label_tab(nama):
    """Label tab bernomor agar urutannya jelas."""
    return [f"{i}. {n}" for i, n in enumerate(nama, start=1)]


def petunjuk_tab(nama):
    """Kalimat di atas deretan tab: bagian ini punya beberapa tab yang perlu dibuka satu per satu."""
    daftar = ", ".join(f"<b>{i}. {html.escape(n)}</b>" for i, n in enumerate(nama, start=1))
    st.markdown(f'<div class="petunjuk-tab">Bagian ini terdiri dari {len(nama)} tab: {daftar}. '
                "Klik nama tab di bawah untuk berpindah.</div>", unsafe_allow_html=True)


def judul_tab(teks, penjelasan=""):
    """Judul di awal isi tab, supaya isi yang sedang dibaca jelas walau label tab tidak diperhatikan."""
    st.markdown(f'<p class="judul-tab">{html.escape(teks)}</p>'
                + (f'<p class="sub-tab">{html.escape(penjelasan)}</p>' if penjelasan else ""),
                unsafe_allow_html=True)


CSS_FONT = """<style>@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');</style>"""

# Lapisan tema: dipasang SETELAH CSS dasar sehingga menimpa gayanya. Hanya mengubah tampilan, bukan isi.
CSS_TEMA = """
<style>
:root {--aksen: #1e3a8a; --aksen-muda: #EEF0F5;}
html, body, [class*="css"], .stApp, button, input, textarea, select {
    font-family: "Plus Jakarta Sans", "Inter", "Segoe UI", "Helvetica Neue", Arial, sans-serif !important;}

#MainMenu, footer, [data-testid="stDecoration"], [data-testid="stStatusWidget"],
[data-testid="stToolbarActions"], [data-testid="stMainMenu"], [data-testid="stAppDeployButton"] {
    display: none !important;}
[data-testid="stHeader"] {background: transparent;}
[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"] {
    display: flex !important; visibility: visible !important;}

/* halaman: latar abu-lavender, isi langsung di atasnya */
.stApp {background: #F5F6FA;}
.block-container {max-width: 980px; background: transparent; border: none; box-shadow: none;
                  padding: 3rem 3rem 4rem; margin: 0 auto;}
hr {border-color: #E8EAF0;}

/* teks */
h1, h2, h3, h4, h5 {color: #101828; letter-spacing: -0.02em;}
h2 {font-size: 1.7rem; font-weight: 700;}
h3 {font-size: 1.15rem; font-weight: 650;}
.stMarkdown p, .stMarkdown li {color: #475467; font-size: .93rem; line-height: 1.7;}
.penanda {display: inline-block; background: #E8EAF0; color: #475467; padding: 3px 10px; border-radius: 6px;
          font-size: .66rem; font-weight: 600; letter-spacing: .07em; margin: 0 0 .6rem;}

/* sidebar */
[data-testid="stSidebar"] {background: #FAFAFC; border-right: 1px solid #E8EAF0;}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {padding-top: 1.2rem;}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] > [data-testid="stVerticalBlock"] {
    min-height: calc(100vh - 3.5rem);}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stProgress"]) {margin-top: auto;}
.brand {font-weight: 700; font-size: 1.02rem; color: #101828; letter-spacing: -0.01em;}
.brand-sub {font-size: .72rem; color: #1e3a8a; margin: .15rem 0 1.1rem;}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {font-size: .66rem; letter-spacing: .1em;
    text-transform: uppercase; color: #98A2B3; font-weight: 600;}
/* kartu angka dan grafik */
[data-testid="stMetric"] {background: #FFFFFF; border: 1px solid #E8EAF0; border-radius: 12px; padding: 14px 16px;
                          box-shadow: 0 1px 2px rgba(16,24,40,.04);}
[data-testid="stMetricLabel"] p {font-size: .78rem; color: #667085; font-weight: 500;}
[data-testid="stMetricValue"] {font-size: 1.5rem; font-weight: 650; color: #101828;}
[data-testid="stPlotlyChart"] {background: #FFFFFF; border: 1px solid #E8EAF0; border-radius: 12px; padding: 8px;
                               margin-bottom: .4rem;}

/* tab bergaya garis bawah */
.stTabs [data-baseweb="tab-list"] {gap: 4px; border-bottom: 1px solid #E8EAF0;}
.stTabs [data-baseweb="tab"] {background: transparent; border: none; border-radius: 0; padding: 10px 14px;
                              border-bottom: 2px solid transparent;}
.stTabs [data-baseweb="tab"] p {font-size: .9rem; font-weight: 500; color: #667085;}
.stTabs [aria-selected="true"] {background: transparent; border-bottom: 2px solid #1e3a8a;}
.stTabs [aria-selected="true"] p {color: #1e3a8a; font-weight: 650;}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {display: none;}

/* tombol dan input */
.stButton > button, .stDownloadButton > button {border-radius: 8px; font-weight: 600; font-size: .85rem;
    padding: .5rem 1.1rem; border: 1px solid #D0D5DD; background: #FFFFFF; color: #101828;}
.stButton > button:hover, .stDownloadButton > button:hover {border-color: #1e3a8a; color: #1e3a8a;}
.stButton > button[kind="primary"] {background: #172554; border-color: #172554; color: #FFFFFF;
                                    box-shadow: 0 1px 2px rgba(23,37,84,.3);}
.stButton > button[kind="primary"]:hover {background: #1e3a8a; border-color: #1e3a8a; color: #FFFFFF;}
[class*="st-key-lanjut_"] {display: flex; justify-content: flex-end;}
[data-baseweb="select"] > div, [data-baseweb="input"] > div {border-radius: 8px;}

/* kotak catatan dan kartu penjelasan */
.callout {background: #FFFFFF; border: 1px solid #E8EAF0; border-left: 1px solid #E8EAF0; border-radius: 10px;
          padding: 14px 18px; font-size: .88rem; color: #344054; box-shadow: 0 1px 2px rgba(16,24,40,.04);}
.callout.peringatan {background: #FFFBEB; border: 1px solid #FDE8B0; border-left: 3px solid #F59E0B;}
.callout.hasil {background: #F0FDF4; border: 1px solid #BBF7D0; border-left: 3px solid #22C55E;}
.kartu {border: 1px solid #E8EAF0; border-left: 1px solid #E8EAF0; border-radius: 10px; padding: 12px 16px;
        box-shadow: 0 1px 2px rgba(16,24,40,.04);}
.kartu-judul {color: #1e3a8a;}

/* judul bagian di dalam halaman */
.langkah {border-top: 1px solid #E8EAF0; margin-top: 2.6rem;}
.langkah-no {background: #EEF0F5; color: #1e3a8a; border-radius: 6px; padding: 2px 9px; font-size: .85rem;}

/* tabel */
.tabel-wrap {border: 1px solid #E8EAF0; border-radius: 12px;}
table.tabel-rapi th {background: #F8F9FB; color: #475467; font-size: .78rem; font-weight: 600;
                     border-bottom: 1px solid #E8EAF0;}
table.tabel-rapi td {border-bottom: 1px solid #F1F3F6;}
table.tabel-rapi tbody tr:nth-child(even) td {background: #FFFFFF;}
table.tabel-rapi tbody tr:hover td {background: #F8FAFC;}
table.tabel-rapi tbody tr.sorot td {background: #EEF0F5;}
/* menu tahapan */
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {font-size: .68rem; letter-spacing: .1em;
    text-transform: uppercase; color: #98A2B3; font-weight: 600;}
/* navigasi sidebar: daftar menu dari tombol, tanpa radio button */
[data-testid="stSidebar"][aria-expanded="true"] {min-width: 300px; max-width: 300px;}
.nav-label {font-size: .68rem; letter-spacing: .1em; text-transform: uppercase; color: #94A3B8; font-weight: 600;
            margin: 1.6rem 0 .6rem .3rem;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap: .1rem;}
div[class*="st-key-nav"], div[class*="st-key-nav"] [data-testid="stButton"] {width: 100% !important;}
div[class*="st-key-nav"] button {width: 100%; min-height: 0; justify-content: flex-start !important;
    background: transparent !important; border: none !important; box-shadow: none !important;
    color: #334155 !important; padding: 8px 34px 8px 12px; border-radius: 10px; position: relative;}
div[class*="st-key-nav"] button [data-testid="stMarkdownContainer"] {width: 100%; text-align: left;}
div[class*="st-key-nav"] button p {font-size: .88rem; line-height: 1.35; margin: 0; text-align: left;
                                   color: #334155; font-weight: 500;}
div[class*="st-key-nav"] button:hover {background: #F1F5F9 !important;}
div[class*="st-key-nav"] button:hover p {color: #1e3a8a;}
div[class*="st-key-nav"] button:focus {outline: none; box-shadow: none !important;}
/* menu aktif: latar biru lembut, teks navy tebal, titik navy di kanan (ruangnya sudah disediakan padding) */
div[class*="st-key-navon_"] button {background: #F0F6FF !important;}
div[class*="st-key-navon_"] button p {font-weight: 700; color: #1e3a8a;}
div[class*="st-key-navon_"] button::after {content: ""; position: absolute; right: 14px; top: 50%;
    transform: translateY(-50%); width: 8px; height: 8px; border-radius: 50%; background: #172554;}
/* induk "5. Data Clustering": tanda panah kecil, tebal saat tahap 5 dibuka */
div[class*="st-key-navgrp_"] button::after {content: ""; position: absolute; right: 16px; top: 42%;
    width: 7px; height: 7px; border-right: 1.5px solid #94A3B8; border-bottom: 1.5px solid #94A3B8;
    transform: rotate(45deg);}
div[class*="st-key-navgrp_on_"] button p {font-weight: 700; color: #1e3a8a;}
/* submenu: menjorok dengan garis vertikal tipis di kiri */
.st-key-nav_sub {width: calc(100% - 18px) !important; margin: 0 0 .2rem 18px; padding-left: 8px;
                 border-left: 1.5px solid #E2E8F0;}
.st-key-nav_sub button {padding-top: 6px; padding-bottom: 6px;}
.st-key-nav_sub button p {font-size: .82rem; color: #64748B; font-weight: 500;}
.st-key-nav_sub div[class*="st-key-navon_"] button p {color: #1e3a8a; font-weight: 700;}
</style>
"""


CSS_RATA_KIRI = """
<style>
div[class*="st-key-nav"] button,
div[class*="st-key-nav"] button > div,
div[class*="st-key-nav"] button [data-testid="stMarkdownContainer"],
div[class*="st-key-nav"] button p {justify-content: flex-start !important; text-align: left !important;
                                   align-items: center; width: 100%;}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stProgress"]) {margin-top: 1.4rem;}
</style>
"""

def terapkan_gaya():
    """Gaya modern: latar abu-lavender, sidebar ringkas, huruf Plus Jakarta Sans, satu warna aksen biru."""
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(CSS_FONT, unsafe_allow_html=True)
    st.markdown(CSS_TEMA, unsafe_allow_html=True)
    st.markdown(CSS_RATA_KIRI, unsafe_allow_html=True)

def _tebal(teks):
    aman = html.escape(teks).replace("\n", "<br>")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", aman)


def catatan(teks, jenis=""):
    """Kotak catatan netral (callout). Teks **tebal** didukung. jenis='peringatan' untuk warna oranye."""
    st.markdown(f'<div class="callout {jenis}">{_tebal(teks)}</div>', unsafe_allow_html=True)


def judul(teks, penjelasan, kunci_panduan=None):
    """Judul halaman: penanda tahap, judul, kalimat pengantar, dan kotak Intinya/Langkah (selalu tampil)."""
    cocok = re.match(r"(\d+)([AB]?)\.", teks)
    if cocok:
        bagian = f" · Bagian {cocok.group(2)}" if cocok.group(2) else ""
        st.markdown(f'<div class="penanda">Tahap {cocok.group(1)} dari {JUMLAH_TAHAP}{bagian}</div>',
                    unsafe_allow_html=True)
    st.header(teks)
    st.write(penjelasan)
    kunci = kunci_panduan or (cocok.group(1) + cocok.group(2) if cocok else None)
    if cocok and kunci is not None:
        kunci = int(kunci) if str(kunci).isdigit() else kunci
        if kunci in istilah.PANDUAN:
            intinya, langkah = istilah.PANDUAN[kunci]
            catatan(f"**Intinya:** {intinya}\n**Langkah:** {langkah}")
    st.divider()


def langkah(nomor, teks, tujuan=""):
    """Judul satu bagian di dalam halaman: nomor + judul + satu kalimat tujuan."""
    st.markdown(f'<div class="langkah"><span class="langkah-no">{html.escape(str(nomor))}</span>'
                f'<span class="langkah-judul">{html.escape(teks)}</span></div>'
                + (f'<div class="langkah-ket">{html.escape(tujuan)}</div>' if tujuan else ""),
                unsafe_allow_html=True)


def kartu_penjelasan(butir):
    """Penjelasan singkat yang langsung terlihat: [(judul, teks), ...] ditata dua kolom."""
    isi = "".join(f'<div class="kartu"><div class="kartu-judul">{html.escape(j)}</div>'
                  f'<div class="kartu-teks">{_tebal(t)}</div></div>' for j, t in butir)
    st.markdown(f'<div class="kartu-grid">{isi}</div>', unsafe_allow_html=True)


def tabel_alur(butir):
    """Tabel alur evaluasi: [(tahap, tujuan, cara membaca), ...], selalu tampil."""
    d = pd.DataFrame(butir, columns=["Tahap evaluasi", "Tujuan", "Cara membaca"])
    tabel_rapi(d, pendek=["Tahap evaluasi"])


def arti_status(hasil, c_std, k, nama_fitur, kolom, terbuka=True):
    """Arti tiap status: penyebab (dari data) dan tindakan Dinas. Langsung tampil, tanpa expander."""
    status = nama_status(k)
    tabel_s = istilah.tabel_status(hasil, c_std, k, status, nama_fitur, kolom)
    st.markdown("##### Arti status: penyebab dan tindakan Dinas")
    catatan(istilah.CATATAN_RELATIF)
    st.caption(istilah.acuan_penamaan(nama_fitur, k))
    for _, r in tabel_s.sort_values("Nomor_Cluster").iterrows():
        st.markdown(
            f'<div class="status-blok"><p><b>{html.escape(r["Status"])}</b> &nbsp;'
            f'{r["Jumlah_Lembaga"]} lembaga ({str(r["Persen"]).replace(".", ",")}%)</p>'
            f'<p><b>Penyebab:</b> {html.escape(r["Penyebab"])}</p>'
            f'<p><b>Tindakan Dinas:</b> {html.escape(r["Tindakan_Dinas"])}</p></div>',
            unsafe_allow_html=True)
    skala = istilah.catatan_skala(nama_fitur)
    st.caption(f"Menonjol = nilai di atas +{istilah.AMBANG_CIRI} atau di bawah -{istilah.AMBANG_CIRI} "
               f"simpangan baku dari rata-rata seluruh lembaga. {skala}".replace("0.5", "0,5"))


def prasyarat(kunci, pesan, halaman_tujuan):
    """Hentikan halaman jika tahap sebelumnya belum selesai."""
    if kunci not in st.session_state:
        st.info(pesan)
        tombol_lanjut(f"Buka {halaman_tujuan}", halaman_tujuan)
        st.stop()
    return st.session_state[kunci]


def bulatkan(df, n=3):
    df = df.copy()
    for c in df.columns:
        if pd.api.types.is_float_dtype(df[c]):
            df[c] = df[c].round(n)
    return df


def tabel(df, tinggi=None, indeks=False):
    """Tabel interaktif (bisa digulir dan diurutkan). Dipakai untuk daftar data yang panjang."""
    df = bulatkan(df)
    for c in df.columns:   # kolom teks yang isinya campuran angka/teks dijadikan teks agar tampil rapi
        if df[c].dtype == object and df[c].map(type).nunique() > 1:
            df[c] = df[c].map(lambda v: "" if v is None or (isinstance(v, float) and np.isnan(v)) else str(v))
    opsi = {"hide_index": not indeks}
    if tinggi:
        opsi["height"] = tinggi
    _lebar_penuh(st.dataframe, df, **opsi)


def angka_id(v, desimal=2):
    """Format angka gaya Indonesia: titik ribuan, koma desimal."""
    if v is None or (isinstance(v, (float, np.floating)) and np.isnan(v)):
        return "–"
    if isinstance(v, (bool, np.bool_)):
        return "Ya" if v else "Tidak"
    if isinstance(v, (int, np.integer)):
        return f"{int(v):,}".replace(",", ".")
    if isinstance(v, (float, np.floating)):
        teks = f"{float(v):,.{desimal}f}"
        return teks.replace(",", "\0").replace(".", ",").replace("\0", ".")
    return str(v)


def tabel_rapi(df, desimal=2, tinggi=None, sorot=None, persen=None, pendek=None):
    """Tabel statis yang teksnya tidak terpotong (teks panjang dibungkus ke baris berikutnya).

    desimal : int atau {kolom: int}
    persen  : daftar kolom yang ditampilkan dengan tanda %; bawaan = kolom yang namanya diawali 'Persen'.
    sorot   : daftar boolean per baris untuk menebalkan baris (misalnya K yang direkomendasikan).
    pendek  : daftar kolom yang tidak boleh dibungkus (misalnya nama atribut).
    """
    df = df.reset_index(drop=True)
    persen = set(persen if persen is not None else [c for c in df.columns if str(c).startswith("Persen")])
    pendek = set(pendek or [])
    angka_kol = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])]
    def judul_kolom(c):
        t = html.escape(str(c)).replace("_", "_<wbr>").replace("-", "\u2011")   # "Rata-rata" tidak putus di hubung
        return re.sub(r" (\d)", "\u00a0\\1", t)                                # "Kuartil 1" tidak terpisah

    panjang = {c for c in df.columns if c not in angka_kol and c not in pendek
               and df[c].astype(str).str.len().max() > 30}
    kepala = "".join(f'<th class="{"angka" if c in angka_kol else ""}">{judul_kolom(c)}</th>' for c in df.columns)
    isi = []
    for i, baris in df.iterrows():
        sel = []
        for c in df.columns:
            v = baris[c]
            d = desimal.get(c, 2) if isinstance(desimal, dict) else desimal
            if c in angka_kol and isinstance(v, (int, float, np.integer, np.floating)) and not isinstance(v, bool):
                if isinstance(v, (float, np.floating)) and not np.isnan(v) and float(v).is_integer() and d == 0:
                    v = int(v)
                teks = angka_id(v, 1 if c in persen else d) + ("%" if c in persen and not pd.isna(v) else "")
                sel.append(f'<td class="angka">{teks}</td>')
            else:
                teks = "–" if v is None or (isinstance(v, float) and np.isnan(v)) else \
                    html.escape(str(v)).replace("\n", "<br>")
                sel.append(f'<td class="{"pendek" if c in pendek else "panjang" if c in panjang else ""}">{teks}</td>')
        kelas = ' class="sorot"' if sorot is not None and bool(list(sorot)[i]) else ""
        isi.append(f"<tr{kelas}>{''.join(sel)}</tr>")
    gaya = f' style="max-height:{tinggi}px"' if tinggi else ""
    st.markdown(f'<div class="tabel-wrap"{gaya}><table class="tabel-rapi"><thead><tr>{kepala}</tr></thead>'
                f'<tbody>{"".join(isi)}</tbody></table></div>', unsafe_allow_html=True)


def grafik(fig, tinggi=None):
    """Tampilkan grafik Plotly selebar wadahnya. Grafik bisa diarahkan kursor, diperbesar,
    dan diunduh sebagai gambar lewat ikon kamera di pojok kanan atas."""
    if tinggi:
        fig.update_layout(height=tinggi)
    ada_judul = bool(fig.layout.title.text)
    fig.update_layout(template="plotly_white", margin=dict(t=60 if ada_judul else 20, b=fig.layout.margin.b or 20, l=10, r=20),
                      font=dict(family="Inter, Segoe UI, sans-serif", size=13, color=TEKS), legend_title_text="",
                      hoverlabel=dict(bgcolor="white"), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    fig.update_xaxes(gridcolor="#EEF0F3", linecolor="#D0D5DD")
    fig.update_yaxes(gridcolor="#EEF0F3", linecolor="#D0D5DD")
    if ada_judul:
        fig.update_layout(title_font_size=15, title_x=0, title_xanchor="left")
    # Kunci unik per grafik: dua grafik yang isinya sama tidak boleh bertabrakan di halaman yang sama.
    hitung = st.session_state.setdefault("_hitung_grafik", {})
    dasar = hashlib.md5(fig.to_json().encode("utf-8")).hexdigest()
    hitung[dasar] = hitung.get(dasar, 0) + 1
    _lebar_penuh(st.plotly_chart, fig, key=f"grafik_{dasar}_{hitung[dasar]}")


# ---------- grafik umum ----------
def peta_warna(label_urut):
    """label_urut = daftar teks cluster berurutan dari terendah ke tertinggi -> {teks: warna}."""
    return dict(zip(label_urut, WARNA))


def teks_cluster(nomor, status=None):
    if status:
        return [f"{n} - {status[n]}" for n in nomor]
    return [f"Cluster {n}" for n in nomor]


def _persen_teks(j, total):
    return f"{j} ({j / max(total, 1) * 100:.1f}%)".replace(".", ",")


def grafik_sebaran(pca, label_teks, urut, nama, jenis_pusat="centroid", judul=None, tinggi=520):
    """Sebaran data hasil PCA 2 dimensi. Bintang = centroid K-Means; silang = pusat (rata-rata anggota)."""
    koordinat, varians = pca[0], pca[1]
    df = pd.DataFrame({"K1": koordinat[:, 0], "K2": koordinat[:, 1], "Cluster": list(label_teks), "Nama": list(nama)})
    fig = go.Figure()
    for i, c in enumerate(urut):
        d = df[df["Cluster"] == c]
        fig.add_trace(go.Scatter(
            x=d["K1"], y=d["K2"], mode="markers", name=f"{c} ({len(d)})",
            marker=dict(size=8, color=WARNA[i % len(WARNA)], opacity=0.72, line=dict(width=0.6, color="white")),
            customdata=d["Nama"], hovertemplate="<b>%{customdata}</b><br>" + c + "<extra></extra>"))
    pc = df.groupby("Cluster")[["K1", "K2"]].mean().reindex(list(urut)).dropna()
    if len(pc):
        centroid = jenis_pusat == "centroid"
        fig.add_trace(go.Scatter(
            x=pc["K1"], y=pc["K2"], mode="markers+text",
            name="Centroid K-Means" if centroid else "Pusat cluster (rata-rata anggota)",
            text=[f"C{u.split(' ')[-1] if u.startswith('Cluster') else u.split(' - ')[0]}" for u in pc.index],
            textposition="top center", textfont=dict(size=12, color=TEKS),
            marker=dict(symbol="star" if centroid else "x", size=22 if centroid else 16,
                        color=[WARNA[list(urut).index(u) % len(WARNA)] for u in pc.index],
                        line=dict(width=2, color="#1F1F1F")),
            customdata=list(pc.index),
            hovertemplate=("Centroid " if centroid else "Pusat ") + "%{customdata}<extra></extra>"))
    total = (varians[0] + varians[1]) * 100
    fig.update_layout(title=judul or f"Sebaran data setelah diringkas dengan PCA ({total:.0f}% variasi data terwakili)"
                      .replace(".", ","),
                      legend=dict(orientation="h", y=-0.18, x=0))
    fig.update_xaxes(title=f"Komponen utama 1 ({varians[0] * 100:.0f}% variasi)", zeroline=True,
                     zerolinecolor="#E3E2DF")
    fig.update_yaxes(title=f"Komponen utama 2 ({varians[1] * 100:.0f}% variasi)", zeroline=True,
                     zerolinecolor="#E3E2DF")
    grafik(fig, tinggi=tinggi)


def grafik_jumlah(label_teks, urut, judul="Jumlah anggota tiap cluster"):
    """Batang jumlah anggota tiap cluster, dengan garis batas cluster terlalu kecil (5%) dan terlalu dominan (40%)."""
    hitung = pd.Series(list(label_teks)).value_counts().reindex(list(urut), fill_value=0)
    total = int(hitung.sum())
    fig = go.Figure(go.Bar(
        x=list(hitung.index), y=hitung.values, marker_color=WARNA[:len(hitung)], name="Jumlah anggota",
        text=[_persen_teks(int(j), total) for j in hitung.values], textposition="outside", cliponaxis=False,
        hovertemplate="%{x}<br>%{y} lembaga<extra></extra>"))
    for persen, warna, nama in ((_C.BATAS_KECIL, ORANYE, "Batas terlalu kecil"),
                                (_C.BATAS_DOMINAN, "#B5473A", "Batas terlalu dominan")):
        batas = total * persen / 100
        fig.add_trace(go.Scatter(x=[list(hitung.index)[0], list(hitung.index)[-1]], y=[batas, batas], mode="lines",
                                 line=dict(color=warna, dash="dot", width=2),
                                 name=f"{nama} ({persen:.0f}% = {batas:.0f} lembaga)".replace(".", ","),
                                 hoverinfo="skip"))
    fig.update_layout(title=judul, showlegend=True, bargap=0.35, legend=dict(orientation="h", y=-0.28, x=0))
    fig.update_yaxes(title="Jumlah lembaga", range=[0, max(hitung.max(), total * _C.BATAS_DOMINAN / 100) * 1.22])
    fig.update_xaxes(title="Cluster")
    grafik(fig, tinggi=420)


def _judul_x_tunggal(fig, teks):
    """Satu judul sumbu-x untuk semua panel subplot (menghindari judul yang bertumpuk di tiap panel)."""
    fig.add_annotation(text=teks, xref="paper", yref="paper", x=0.5, y=-0.13, showarrow=False,
                       font=dict(size=12, color="#6B6A66"))


def _garis_batas(fig, **kw):
    """Garis batas sebaran: cluster terlalu kecil (5%) dan terlalu dominan (40%)."""
    fig.add_hline(y=_C.BATAS_KECIL, line_dash="dot", line_color=ORANYE, line_width=1.5, **kw)
    fig.add_hline(y=_C.BATAS_DOMINAN, line_dash="dot", line_color="#B5473A", line_width=1.5, **kw)


def _legenda_batas(fig):
    """Dua entri legenda untuk garis batas (garis subplot tidak punya entri legenda sendiri)."""
    for nama, warna in ((f"Batas terlalu kecil ({_C.BATAS_KECIL:.0f}%)", ORANYE),
                        (f"Batas terlalu dominan ({_C.BATAS_DOMINAN:.0f}%)", "#B5473A")):
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=nama,
                                 line=dict(color=warna, dash="dot", width=2)))


def grafik_sebaran_kandidat(label_per_k, judul="Sebaran anggota tiap cluster pada setiap K"):
    """Perbandingan sebaran anggota antar K: satu panel per K, batang = persentase anggota satu cluster.

    Garis putus-putus menandai batas cluster terlalu kecil (5%) dan terlalu dominan (40%).
    """
    daftar = list(label_per_k)
    fig = make_subplots(rows=1, cols=len(daftar), shared_yaxes=True, horizontal_spacing=0.025,
                        subplot_titles=[f"K = {k}" for k in daftar])
    maks = 0
    for i, k in enumerate(daftar, start=1):
        label = np.asarray(label_per_k[k])
        n = len(label)
        hitung = np.bincount(label)[1:]
        persen = hitung / n * 100
        maks = max(maks, float(persen.max()))
        fig.add_trace(go.Bar(
            x=[f"C{c}" for c in range(1, len(hitung) + 1)], y=persen, marker_color=WARNA[:len(hitung)],
            text=[f"{j}" for j in hitung], textposition="outside", cliponaxis=False, showlegend=False,
            customdata=np.column_stack([hitung, persen]),
            hovertemplate=f"K = {k}<br>%{{x}}: %{{customdata[0]}} anggota (%{{customdata[1]:.1f}}%)<extra></extra>"),
            row=1, col=i)
        _garis_batas(fig, row=1, col=i)
    _legenda_batas(fig)
    fig.update_layout(title=judul, bargap=0.3, margin=dict(b=120),
                      legend=dict(orientation="h", y=-0.26, x=0.5, xanchor="center"))
    fig.update_yaxes(title="Persentase anggota (%)", range=[0, max(maks * 1.2, _C.BATAS_DOMINAN * 1.2)], col=1)
    _judul_x_tunggal(fig, "Nomor cluster (angka di atas batang = jumlah anggota)")
    grafik(fig, tinggi=470)


def grafik_banding_sebaran(label_km, label_ag):
    """Sebaran anggota hasil K-Means dan Agglomerative berdampingan (K boleh berbeda)."""
    fig = make_subplots(rows=1, cols=2, shared_yaxes=True, horizontal_spacing=0.06,
                        subplot_titles=[f"K-Means (K = {len(np.unique(label_km))})",
                                        f"Agglomerative (K = {len(np.unique(label_ag))})"])
    maks = 0
    for i, label in enumerate((label_km, label_ag), start=1):
        label = np.asarray(label)
        hitung = np.bincount(label)[1:]
        persen = hitung / len(label) * 100
        maks = max(maks, float(persen.max()))
        fig.add_trace(go.Bar(
            x=[f"C{c}" for c in range(1, len(hitung) + 1)], y=persen, marker_color=WARNA[:len(hitung)],
            text=[f"{j}" for j in hitung], textposition="outside", cliponaxis=False, showlegend=False,
            customdata=np.column_stack([hitung, persen]),
            hovertemplate="%{x}: %{customdata[0]} anggota (%{customdata[1]:.1f}%)<extra></extra>"), row=1, col=i)
        _garis_batas(fig, row=1, col=i)
    _legenda_batas(fig)
    fig.update_layout(title="Sebaran anggota per cluster: K-Means dan Agglomerative", margin=dict(b=110), bargap=0.35,
                      legend=dict(orientation="h", y=-0.28, x=0.5, xanchor="center"))
    fig.update_yaxes(title="Persentase anggota (%)", range=[0, max(maks * 1.2, _C.BATAS_DOMINAN * 1.2)], col=1)
    _judul_x_tunggal(fig, "Nomor cluster (angka di atas batang = jumlah anggota)")
    grafik(fig, tinggi=400)


# ---------- grafik pemilihan K ----------
def _arsir_kandidat(fig, kandidat, **kw):
    if kandidat:
        fig.add_vrect(x0=min(kandidat) - 0.5, x1=max(kandidat) + 0.5, fillcolor=BIRU, opacity=0.06,
                      line_width=0, annotation_text="daerah kandidat", annotation_position="bottom left",
                      annotation_font_color=BIRU, **kw)


def _tandai_kandidat(fig, tabel, kolom_y, rek, nama_acuan):
    """Kotak pada setiap kandidat K dan tanda khusus pada K yang dipilih (rekomendasi)."""
    nilai = dict(zip(tabel["K"].astype(int), tabel[kolom_y]))
    lain = [k for k in rek["kandidat"] if k != rek["rekomendasi"]]
    if lain:
        fig.add_trace(go.Scatter(x=lain, y=[nilai[k] for k in lain], mode="markers+text", name="Kandidat (kotak)",
                                 text=[f"K = {k}" for k in lain], textposition="top right",
                                 textfont=dict(color=BIRU),
                                 marker=dict(symbol="square-open", size=26, color=BIRU, line=dict(width=2.5)),
                                 hoverinfo="skip"))
    k = rek["rekomendasi"]
    fig.add_trace(go.Scatter(x=[k], y=[nilai[k]], mode="markers+text", name=f"K dipilih (K = {k})",
                             text=[f"<b>K = {k} dipilih</b>"], textposition="top right",
                             textfont=dict(color=ORANYE, size=13),
                             marker=dict(symbol="square", size=26, color="rgba(217,142,74,0.25)",
                                         line=dict(width=3, color=ORANYE)), hoverinfo="skip"))
    if rek["acuan"] != k and rek["acuan"] in nilai:
        fig.add_trace(go.Scatter(x=[rek["acuan"]], y=[nilai[rek["acuan"]]], mode="markers", name=nama_acuan,
                                 marker=dict(symbol="circle-open", size=14, color=TEKS, line=dict(width=2)),
                                 hoverinfo="skip"))


def grafik_elbow(tabel, rek):
    """Grafik Elbow K-Means: kandidat ditandai kotak, K yang dipilih ditandai kotak oranye."""
    fig = go.Figure(go.Scatter(
        x=tabel["K"], y=tabel["Inertia"], mode="lines+markers", name="Inertia",
        line=dict(color=BIRU, width=2.5), marker=dict(size=9),
        customdata=tabel["Penurunan inertia (%)"].fillna(0),
        hovertemplate="K = %{x}<br>Inertia: %{y:,.1f}<br>Turun %{customdata:.1f}% dari K sebelumnya<extra></extra>"))
    _arsir_kandidat(fig, rek["kandidat"])
    _tandai_kandidat(fig, tabel, "Inertia", rek, f"Titik siku (K = {rek['acuan']})")
    fig.update_layout(title=f"Elbow: inertia untuk setiap K (titik siku K = {rek['acuan']})",
                      legend=dict(orientation="h", y=-0.22, x=0))
    fig.update_xaxes(title="Jumlah cluster (K)", dtick=1)
    fig.update_yaxes(title="Inertia (makin kecil = makin rapat)")
    grafik(fig, tinggi=420)


def grafik_silhouette_k(tabel, rek, judul="Silhouette rata-rata untuk setiap K"):
    """Batang Silhouette per K. K yang punya cluster < 5% data diberi warna oranye agar tidak hanya dilihat
    rata-ratanya; batang tertinggi diberi keterangan."""
    d = tabel.dropna(subset=["Silhouette"]).copy()

    def golongan(baris):
        if baris["K"] == rek["rekomendasi"]:
            return "K dipilih"
        if baris["Persen terkecil"] < _C.BATAS_KECIL:
            return "Ada cluster < 5% data"
        if baris["K"] in rek["kandidat"]:
            return "Kandidat lain"
        return "Di luar kandidat"

    d["Golongan"] = d.apply(golongan, axis=1)
    warna = {"K dipilih": BIRU, "Kandidat lain": BIRU_MUDA, "Ada cluster < 5% data": ORANYE,
             "Di luar kandidat": ABU}
    fig = go.Figure()
    for g, w in warna.items():
        s = d[d["Golongan"] == g]
        if s.empty:
            continue
        fig.add_trace(go.Bar(x=s["K"], y=s["Silhouette"], name=g, marker_color=w,
                             text=[istilah.angka(v) for v in s["Silhouette"]], textposition="outside",
                             cliponaxis=False,
                             customdata=np.column_stack([s["Persen terkecil"], s["Persen terbesar"]]),
                             hovertemplate=("K = %{x}<br>Silhouette: %{y:.3f}<br>Cluster terkecil %{customdata[0]:.1f}%"
                                            "<br>Cluster terbesar %{customdata[1]:.1f}%<extra></extra>")))
    t = d.loc[d["Silhouette"].idxmax()]
    if int(t["K"]) != rek["rekomendasi"]:
        fig.add_annotation(x=int(t["K"]), y=float(t["Silhouette"]) * 1.12, showarrow=False,
                           text="tertinggi, tetapi<br>ada cluster < 5%" if t["Persen terkecil"] < _C.BATAS_KECIL
                           else "tertinggi", font=dict(color=ORANYE, size=11))
    fig.update_layout(title=judul, legend=dict(orientation="h", y=-0.22, x=0), bargap=0.3)
    fig.update_xaxes(title="Jumlah cluster (K)", dtick=1)
    fig.update_yaxes(title="Silhouette (makin besar makin baik)", range=[0, d["Silhouette"].max() * 1.3])
    grafik(fig, tinggi=420)


def grafik_dendrogram(icoord, dcoord, ivl, ambang=None, k=None):
    """Dendrogram (diringkas). Garis putus-putus = batas pemotongan untuk K yang dipilih."""
    x, y = [], []
    for xs, ys in zip(icoord, dcoord):
        x += list(xs) + [None]
        y += list(ys) + [None]
    fig = go.Figure(go.Scatter(x=x, y=y, mode="lines", line=dict(color="#5B7C99", width=1.5),
                               hoverinfo="skip", name="Penggabungan dua kelompok"))
    if ambang is not None:
        batas_x = [min(v for v in x if v is not None), max(v for v in x if v is not None)]
        fig.add_trace(go.Scatter(x=batas_x, y=[ambang, ambang], mode="lines", line=dict(color=ORANYE, dash="dash",
                                                                                         width=2),
                                 name="Batas pemotongan" + (f" (K = {k})" if k else ""), hoverinfo="skip"))
    fig.update_layout(title="Dendrogram (30 kelompok terakhir)", legend=dict(orientation="h", y=-0.35, x=0))
    fig.update_xaxes(tickmode="array", tickvals=[5 + 10 * i for i in range(len(ivl))], ticktext=ivl,
                     tickangle=-90, title="Kelompok data (angka dalam kurung = jumlah lembaga dalam kelompok)",
                     showgrid=False)
    fig.update_yaxes(title="Jarak penggabungan (Ward)")
    grafik(fig, tinggi=470)


def grafik_jarak_penggabungan(tabel, rek):
    """Padanan 'Elbow' untuk metode hirarki: jarak saat K turun ke K-1, kandidat ditandai kotak."""
    fig = go.Figure(go.Scatter(x=tabel["K"], y=tabel["Jarak_Penggabungan"], mode="lines+markers",
                               name="Jarak penggabungan", line=dict(color=BIRU, width=2.5), marker=dict(size=9),
                               hovertemplate="K = %{x}<br>Jarak: %{y:,.2f}<extra></extra>"))
    _arsir_kandidat(fig, rek["kandidat"])
    _tandai_kandidat(fig, tabel, "Jarak_Penggabungan", rek, f"Lonjakan terbesar (K = {rek['acuan']})")
    fig.update_layout(title=f"Jarak penggabungan untuk setiap K (lonjakan terbesar K = {rek['acuan']})",
                      legend=dict(orientation="h", y=-0.22, x=0))
    fig.update_xaxes(title="Jumlah cluster (K)", dtick=1)
    fig.update_yaxes(title="Jarak penggabungan K menjadi K-1")
    grafik(fig, tinggi=420)


def grafik_silhouette_plot(nilai, label, judul, status=None, tinggi=None):
    """Silhouette plot: nilai silhouette setiap anggota, dikelompokkan per cluster dan diurutkan.

    Nilai negatif ditampilkan apa adanya (anggota lebih mirip cluster lain).
    """
    label = np.asarray(label)
    n = len(label)
    celah = max(4, int(n * 0.02))
    fig = go.Figure()
    y0, tick_y, tick_t = 0, [], []
    for c in sorted(np.unique(label)):
        v = np.sort(nilai[label == c])[::-1]
        ys = np.arange(y0, y0 + len(v))
        nama = f"{c} - {status[c]}" if status else f"Cluster {c}"
        neg = int((v < 0).sum())
        fig.add_trace(go.Bar(x=v, y=ys, orientation="h", name=f"{nama} (n = {len(v)})", width=1.0,
                             marker=dict(color=WARNA[(c - 1) % len(WARNA)], line=dict(width=0)),
                             hovertemplate=f"{nama}<br>Silhouette: %{{x:.3f}}<extra></extra>"))
        tick_y.append(y0 + len(v) / 2)
        tick_t.append(f"C{c}" + (f" ({neg} negatif)" if neg else ""))
        y0 += len(v) + celah
    rata = float(np.mean(nilai))
    fig.add_vline(x=0, line_color="#9B9A97", line_width=1)
    fig.add_trace(go.Scatter(x=[rata, rata], y=[0, y0 - celah], mode="lines",
                             line=dict(color=ORANYE, dash="dash", width=2),
                             name=f"Rata-rata = {istilah.angka(rata)}", hoverinfo="skip"))
    fig.update_layout(title=judul, bargap=0, showlegend=True, legend=dict(orientation="h", y=-0.16, x=0))
    fig.update_yaxes(tickmode="array", tickvals=tick_y, ticktext=tick_t, autorange="reversed", showgrid=False,
                     title="Cluster (anggota diurutkan dari nilai tertinggi)")
    fig.update_xaxes(title="Nilai silhouette tiap anggota (-1 sampai 1)",
                     range=[min(-0.3, float(np.min(nilai)) - 0.05), 1.0], dtick=0.2)
    grafik(fig, tinggi=tinggi or max(440, int(n * 1.3) + 160))


# ---------- grafik EDA per jenis atribut ----------
def grafik_numerik(df, kolom):
    """Histogram (dengan garis rata-rata dan median) satu atribut numerik."""
    s = pd.to_numeric(df[kolom], errors="coerce").dropna()
    nama = A.nama_tampilan(kolom)
    fig = go.Figure(go.Histogram(x=s, nbinsx=25, marker_color="#5B7C99", showlegend=False,
                                 hovertemplate="Rentang %{x}<br>%{y} lembaga<extra></extra>"))
    fig.add_vline(x=float(s.mean()), line_dash="dash", line_color=ORANYE,
                  annotation_text=f"rata-rata {istilah.angka(s.mean(), 2)}", annotation_position="top right")
    fig.add_vline(x=float(s.median()), line_dash="dot", line_color=BIRU,
                  annotation_text=f"median {istilah.angka(s.median(), 2)}", annotation_position="top left")
    fig.update_layout(title=f"Sebaran {nama} ({kolom})", bargap=0.05)
    fig.update_xaxes(title=f"Nilai {nama}")
    fig.update_yaxes(title="Jumlah lembaga")
    grafik(fig, tinggi=400)


def grafik_biner(df, kolom):
    """Jumlah dan persentase nilai 0 dan 1 pada atribut biner."""
    s = df[kolom].dropna()
    kode = A.arti_kode(kolom) or {1: "1", 0: "0"}
    nilai = [1, 0]
    jumlah = [int((s == v).sum()) for v in nilai]
    label = [f"{v} = {kode[v]}" for v in nilai]
    fig = go.Figure(go.Bar(x=label, y=jumlah, marker_color=[BIRU, ABU],
                           text=[_persen_teks(j, len(s)) for j in jumlah], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}<br>%{y} lembaga<extra></extra>"))
    fig.update_layout(title=f"Jumlah nilai 0 dan 1: {A.nama_tampilan(kolom)} ({kolom})", bargap=0.45)
    fig.update_yaxes(title="Jumlah lembaga", range=[0, max(jumlah) * 1.22])
    fig.update_xaxes(title=None, type="category")
    grafik(fig, tinggi=380)


def grafik_kode(df, kolom):
    """Frekuensi tiap kode kategori (misalnya 3 = A ... 0 = belum terakreditasi)."""
    t = A.statistik_kode(df, kolom)
    label = [f"{k} = {a}" for k, a in zip(t["Kode"], t["Arti"])]
    fig = go.Figure(go.Bar(x=label, y=t["Jumlah"], marker_color="#5B7C99",
                           text=[_persen_teks(int(j), int(t["Jumlah"].sum())) for j in t["Jumlah"]],
                           textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}<br>%{y} lembaga<extra></extra>"))
    fig.update_layout(title=f"Jumlah tiap kode: {A.nama_tampilan(kolom)} ({kolom})", bargap=0.4)
    fig.update_yaxes(title="Jumlah lembaga", range=[0, t["Jumlah"].max() * 1.22])
    fig.update_xaxes(title="Kode = arti", type="category")
    grafik(fig, tinggi=380)


def grafik_kategori(df, kolom, maks=15):
    """Batang mendatar jumlah data per nilai atribut kategori teks."""
    hitung = df[kolom].value_counts()
    total = int(hitung.sum())
    lain = hitung.iloc[maks:].sum() if len(hitung) > maks else 0
    hitung = hitung.iloc[:maks]
    if lain:
        hitung = pd.concat([hitung, pd.Series({f"Lainnya ({len(df[kolom].value_counts()) - maks} nilai)": lain})])
    fig = go.Figure(go.Bar(y=[str(i) for i in hitung.index], x=hitung.values, orientation="h", marker_color="#5B7C99",
                           text=[_persen_teks(int(j), total) for j in hitung.values], textposition="outside",
                           cliponaxis=False, hovertemplate="%{y}: %{x} lembaga<extra></extra>"))
    fig.update_layout(title=f"Jumlah tiap kategori: {A.nama_tampilan(kolom)} ({kolom})")
    fig.update_yaxes(autorange="reversed", title=None)
    fig.update_xaxes(title="Jumlah lembaga", range=[0, hitung.max() * 1.25])
    grafik(fig, tinggi=max(260, 34 * len(hitung) + 120))


def grafik_perubahan(per_kolom):
    """Batang bertumpuk: jumlah nilai yang diisi, diubah, atau dikosongkan pada data olahan, per kolom."""
    d = per_kolom[per_kolom["Berbeda"] > 0]
    if d.empty:
        return
    d = d.sort_values("Berbeda")
    fig = go.Figure()
    for nama, warna in (("Diisi", BIRU_MUDA), ("Diubah", ORANYE), ("Dikosongkan", ABU)):
        fig.add_bar(y=d["Kolom"], x=d[nama], name=nama, orientation="h", marker_color=warna,
                    hovertemplate="%{y}: %{x} lembaga (" + nama.lower() + ")<extra></extra>")
    fig.update_layout(title="Jumlah nilai yang berbeda antara data asli dan data olahan", barmode="stack")
    fig.update_xaxes(title="Jumlah lembaga")
    fig.update_yaxes(title=None)
    grafik(fig, tinggi=max(260, 56 * len(d) + 140))


def grafik_metrik(d, judul):
    """Batang perbandingan metode untuk satu ukuran (kolom: Metode, Nilai)."""
    fig = go.Figure(go.Bar(x=d["Metode"], y=d["Nilai"], marker_color=[BIRU, ORANYE][:len(d)],
                           text=[istilah.angka(v) for v in d["Nilai"]], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y:.3f}<extra></extra>"))
    fig.update_layout(title=judul, showlegend=False, bargap=0.5)
    fig.update_yaxes(title="Silhouette", range=[0, max(d["Nilai"]) * 1.3])
    grafik(fig, tinggi=330)


def grafik_centroid(c_std, nama_fitur, urut, judul):
    """Batang per cluster: nilai centroid tiap atribut. Biru = di atas rata-rata, oranye = di bawah."""
    d = c_std[list(nama_fitur)].copy()
    d.columns = [A.nama_tampilan(c) for c in nama_fitur]
    d.index = list(urut)
    panjang = d.reset_index(names="Cluster").melt(id_vars="Cluster", var_name="Atribut", value_name="Nilai")
    panjang["Posisi"] = np.where(panjang["Nilai"] >= 0, "Di atas rata-rata", "Di bawah rata-rata")
    fig = px.bar(panjang, x="Nilai", y="Atribut", color="Posisi", orientation="h", facet_col="Cluster",
                 facet_col_wrap=2, facet_col_spacing=0.18, facet_row_spacing=0.14,
                 color_discrete_map={"Di atas rata-rata": BIRU, "Di bawah rata-rata": ORANYE},
                 category_orders={"Cluster": list(urut), "Atribut": list(d.columns),
                                  "Posisi": ["Di atas rata-rata", "Di bawah rata-rata"]})
    fig.update_traces(texttemplate="%{x:.2f}", textposition="outside", cliponaxis=False,
                      hovertemplate="%{y}: %{x:.2f}<extra></extra>")
    fig.for_each_annotation(lambda a: a.update(text="<b>" + a.text.split("=")[-1] + "</b>"))
    batas = max(3.0, float(np.ceil(np.abs(panjang["Nilai"]).max() + 0.5)))
    fig.update_xaxes(range=[-batas, batas], zeroline=True, zerolinecolor=TEKS, title=None, showgrid=False)
    fig.update_yaxes(title=None, autorange="reversed", showticklabels=True)
    fig.update_layout(title=judul, legend=dict(orientation="h", y=-0.12, x=0))
    baris = -(-len(d) // 2)
    grafik(fig, tinggi=150 + 210 * baris)


def grafik_wilayah(panjang, kol_wilayah, urut):
    """Batang bertumpuk jumlah anggota tiap cluster per wilayah (kolom: <wilayah>, Cluster, Jumlah)."""
    total = panjang.groupby(kol_wilayah)["Jumlah"].sum().sort_values(ascending=False)
    panjang = panjang.copy()
    panjang["Teks"] = panjang["Jumlah"].astype(str).where(panjang["Jumlah"] > 0, "")
    fig = px.bar(panjang, y=kol_wilayah, x="Jumlah", color="Cluster", text="Teks", orientation="h",
                 color_discrete_map=peta_warna(urut),
                 category_orders={"Cluster": list(urut), kol_wilayah: list(total.index)})
    fig.update_traces(textposition="inside", insidetextanchor="middle",
                      hovertemplate="%{y}<br>%{fullData.name}: %{x}<extra></extra>")
    fig.update_yaxes(autorange="reversed", title=None)
    fig.update_xaxes(title="Jumlah lembaga")
    fig.update_layout(title=f"Komposisi cluster per {kol_wilayah.lower()}", legend=dict(orientation="h", y=-0.15, x=0))
    grafik(fig, tinggi=max(300, 34 * len(total) + 140))


def peta(df, label_teks, urut):
    """Peta titik lokasi berwarna menurut cluster (butuh kolom Latitude & Longitude)."""
    d = df[["Latitude", "Longitude"]].copy()
    d["Cluster"] = list(label_teks)
    d["Nama"] = df["Nama"].astype(str).values if "Nama" in df.columns else ""
    d = d.dropna(subset=["Latitude", "Longitude"])
    if d.empty:
        st.info("Tidak ada data dengan koordinat yang valid.")
        return
    rentang = max(d["Latitude"].max() - d["Latitude"].min(), d["Longitude"].max() - d["Longitude"].min(), 0.01)
    zoom = float(np.clip(np.log2(360 * 600 / (512 * rentang)) - 0.3, 3, 16))
    fungsi = getattr(px, "scatter_map", None)
    kw = dict(lat="Latitude", lon="Longitude", color="Cluster", hover_name="Nama",
              color_discrete_map=peta_warna(urut), category_orders={"Cluster": list(urut)},
              hover_data={"Latitude": False, "Longitude": False, "Cluster": True}, zoom=zoom,
              center=dict(lat=float(d["Latitude"].mean()), lon=float(d["Longitude"].mean())))
    if fungsi is not None:
        fig = fungsi(d, map_style="carto-positron", **kw)
    else:                                  # plotly lama (< 5.24)
        fig = px.scatter_mapbox(d, mapbox_style="carto-positron", **kw)
    fig.update_traces(marker=dict(size=11))
    fig.update_layout(legend=dict(orientation="h", y=1.02, x=0))
    grafik(fig, tinggi=560)


# ---------- perhitungan yang di-cache (supaya tidak diulang saat halaman dimuat ulang) ----------
@st.cache_data(show_spinner="Menghitung Elbow dan Silhouette K-Means...")
def hitung_sapu_kmeans(X, k_maks, n_init, seed):
    return _C.sapu_kmeans(X, k_maks, n_init, seed)


@st.cache_data(show_spinner="Menghitung Silhouette Agglomerative...")
def hitung_sapu_agglo(X, k_maks, linkage_metode):
    return _C.sapu_agglomerative(X, k_maks, linkage_metode)


@st.cache_data(show_spinner="Menyusun pohon penggabungan...")
def hitung_pohon(X, linkage_metode):
    return _C.pohon_hirarki(X, linkage_metode)
