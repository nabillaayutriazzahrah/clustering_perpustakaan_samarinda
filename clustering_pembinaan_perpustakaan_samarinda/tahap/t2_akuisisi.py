"""Tahap 2 - Data Acquisition: unggah file Excel dan baca isinya."""
import io

import pandas as pd
import streamlit as st

from core import perbandingan as B
from core import preparation as P
from core import ui

TIDAK_DIPAKAI = "(tidak dipakai)"


@st.cache_data(show_spinner=False)
def baca_excel(isi):
    """Baca seluruh sheet. Hasil cache disalin setiap dipakai, jadi aman dari perubahan."""
    return pd.read_excel(io.BytesIO(isi), sheet_name=None)


@st.cache_data(show_spinner=False)
def baca_excel_apa_adanya(isi):
    """Seluruh sheet tanpa judul kolom, untuk mengenali sheet database asli yang judulnya bertingkat."""
    return pd.read_excel(io.BytesIO(isi), sheet_name=None, header=None)


def _unggah_file(label, kunci, bantuan):
    """(nama_file, isi_bytes). Hanya dari file yang diunggah pengguna."""
    berkas = st.file_uploader(label, type=["xlsx", "xlsm"], key=f"unggah_{kunci}", help=bantuan)
    if berkas is not None:
        return berkas.name, berkas.getvalue()
    return None, None


def _ringkasan_sumber(nama_file, sheets, sheet_utama, sheet_k, sheet_asli=None):
    baris = []
    for s, d in sheets.items():
        peran = ("Data olahan (dipakai untuk clustering)" if s == sheet_utama else
                 "Data asli dari perpustakaan (pembanding)" if s == sheet_asli else
                 "Koordinat lokasi (untuk peta)" if s == sheet_k else "Tidak dipakai")
        baris.append({"Sheet": s, "Baris data": len(d), "Kolom": d.shape[1], "Peran": peran})
    return pd.DataFrame(baris)


def render():
    ui.judul("2. Data Acquisition",
             "Unggah satu file Excel yang berisi data asli dari perpustakaan dan data olahan (Data Cluster "
             "Pembinaan), lalu muat ke aplikasi. File Anda hanya dibaca dan tidak pernah diubah; seluruh "
             "pengolahan dilakukan pada salinan di memori.")

    st.subheader("A. Data olahan (Data Cluster Pembinaan)")
    nama_file, isi = _unggah_file("Unggah file Excel data utama", "utama",
                                  "Satu file berisi sheet data asli, sheet data olahan, dan (opsional) sheet koordinat.")
    if isi is None:
        st.info("Unggah file Excel untuk melanjutkan. Satu file cukup: berisi data asli dan data olahan.")
        _tampilkan_status()
        return

    try:
        sheets = baca_excel(isi)
    except Exception as e:  # file rusak / bukan Excel
        st.error(f"File tidak dapat dibaca: {e}")
        return

    apa_adanya = baca_excel_apa_adanya(isi)
    nama_sheet = list(sheets.keys())
    asli_otomatis = next((s for s in nama_sheet if B.tampak_data_asli(apa_adanya[s])), None)
    bukan_koordinat = [s for s in nama_sheet if s != asli_otomatis and P.deteksi_koordinat(sheets[s]) is None]
    awal_utama = next((s for s in bukan_koordinat if "cluster" in s.lower() or "pembinaan" in s.lower()),
                      bukan_koordinat[0] if bukan_koordinat else nama_sheet[0])
    sheet_utama = st.selectbox("Sheet data olahan (dipakai untuk clustering)", nama_sheet,
                               index=nama_sheet.index(awal_utama),
                               help="Sheet adalah 'lembar' di dalam file Excel. Pilih sheet Data Cluster Pembinaan.")
    df = sheets[sheet_utama]

    a, b, c = st.columns(3)
    a.metric("Baris data lembaga", ui.angka_id(len(df)))
    b.metric("Jumlah kolom (atribut)", df.shape[1])
    kol_nama = next((k for k in df.columns if "nama" in str(k).lower()), None)
    c.metric("Nama lembaga unik", df[kol_nama].nunique() if kol_nama else "-")
    ui.catatan(f"**Dataset awal berjumlah {ui.angka_id(len(df))} baris data lembaga** "
               f"dan {df.shape[1]} kolom, dibaca dari file **{nama_file}**, sheet **{sheet_utama}**. "
               "Baris judul kolom di Excel tidak dihitung, jadi baris data pertama berada di baris 2 Excel.")
    if P.butuh_transformasi(df):
        ui.catatan("**Data olahan ini sudah diperbaiki tetapi belum dibersihkan.** Belum ada kolom hasil hitungan "
                   "(skala log, kode akreditasi, dan sebagainya). Pembersihan dan pembentukan atributnya dikerjakan "
                   "di Tahap 4, jadi seluruh prosesnya terlihat di aplikasi.")
    else:
        ui.catatan("**File ini sudah berisi kolom hasil hitungan** (mis. LOG_KUNJUNGAN). Gunakan data olahan tanpa kolom hasil hitungan; kolom tersebut dibentuk di Tahap 4.",
                   "peringatan")
    st.markdown("**Cuplikan 10 baris pertama**")
    ui.tabel(df.head(10).astype(str).replace({"nan": "", "None": "", "NaT": ""}))

    st.subheader("B. Data asli dari perpustakaan (pembanding)")
    st.write("Sheet ini berisi data yang benar-benar awal dari perpustakaan. Data asli tidak dipakai untuk menghitung "
             "cluster; hanya dibandingkan dengan data olahan agar terlihat apa saja yang diperbaiki. "
             "Perbandingannya ada di Tahap 3.")
    lain_asli = [s for s in nama_sheet if s != sheet_utama]
    pilihan_asli = [TIDAK_DIPAKAI] + lain_asli
    sheet_asli = st.selectbox("Sheet data asli (database)", pilihan_asli,
                              index=pilihan_asli.index(asli_otomatis) if asli_otomatis in pilihan_asli else 0)
    asli = None
    if sheet_asli != TIDAK_DIPAKAI:
        asli = B.baca_database_asli(apa_adanya[sheet_asli])
        if asli is None:
            st.warning("Sheet ini tidak memiliki judul kolom NAMA LEMBAGA, jadi tidak bisa dibandingkan.")
        else:
            a1, a2, a3 = st.columns(3)
            a1.metric("Baris data asli", ui.angka_id(len(asli)))
            a2.metric("Kolom data asli", asli.shape[1] - 1)
            a3.metric("Selisih baris dengan data olahan", ui.angka_id(len(asli) - len(df)))
            ui.catatan(f"**Data asli berjumlah {ui.angka_id(len(asli))} baris**, dibaca dari sheet **{sheet_asli}**. "
                       "Judul kolomnya terdiri dari dua baris, dan keduanya sudah digabung otomatis.")

    st.subheader("C. Koordinat lokasi (opsional)")
    st.write("Jika file memiliki sheet berisi nama lembaga beserta latitude dan longitude, "
             "koordinat akan digabungkan ke hasil akhir agar bisa dipetakan. Koordinat tidak dipakai "
             "untuk menghitung cluster.")
    lain = [s for s in nama_sheet if s not in (sheet_utama, sheet_asli)]
    otomatis = [s for s in lain if P.deteksi_koordinat(sheets[s]) is not None]
    pilihan_k = [TIDAK_DIPAKAI] + lain
    sheet_k = st.selectbox("Sheet koordinat", pilihan_k,
                           index=pilihan_k.index(otomatis[0]) if otomatis else 0)
    koordinat = None
    if sheet_k != TIDAK_DIPAKAI:
        dk = sheets[sheet_k]
        tebak = P.deteksi_koordinat(dk) or {"nama": dk.columns[0], "lat": dk.columns[0],
                                            "lon": dk.columns[0]}
        kol = list(dk.columns)
        c1, c2, c3 = st.columns(3)
        kn = c1.selectbox("Kolom nama lembaga", kol, index=kol.index(tebak["nama"]), format_func=str)
        kl = c2.selectbox("Kolom latitude", kol, index=kol.index(tebak["lat"]), format_func=str)
        kb = c3.selectbox("Kolom longitude", kol, index=kol.index(tebak["lon"]), format_func=str)
        koordinat = {"df": dk, "nama": kn, "lat": kl, "lon": kb, "sheet": sheet_k}

    st.markdown("##### Ringkasan sumber data")
    ui.tabel_rapi(_ringkasan_sumber(nama_file, sheets, sheet_utama, None if koordinat is None else sheet_k,
                                    sheet_asli if asli is not None else None))

    st.divider()
    if st.button("Muat data ke aplikasi", type="primary"):
        ui.hapus_hasil_mulai_dari("data")
        for kunci in [k for k in st.session_state if str(k).startswith("p_")]:
            del st.session_state[kunci]          # pilihan lama tidak berlaku untuk data baru
        st.session_state["data"] = {"df": df.copy(), "nama_file": nama_file, "sheet": sheet_utama,
                                    "koordinat": koordinat, "asli": None if asli is None else asli.copy(),
                                    "sheet_asli": sheet_asli if asli is not None else None}
        st.success(f"Data dimuat: {ui.angka_id(len(df))} baris data lembaga, {df.shape[1]} kolom. "
                   + (f"Data asli ({ui.angka_id(len(asli))} baris) ikut dimuat sebagai pembanding. "
                      if asli is not None else "")
                   + "Silakan lanjut ke Tahap 3.")
    _tampilkan_status()


def _tampilkan_status():
    data = st.session_state.get("data")
    if data:
        st.caption(f"Data yang sedang aktif: {data['nama_file']} / sheet {data['sheet']} "
                   f"({ui.angka_id(len(data['df']))} baris data lembaga)."
                   + (f" Data asli pembanding: sheet {data['sheet_asli']} ({ui.angka_id(len(data['asli']))} baris)."
                      if data.get("asli") is not None else ""))
        ui.tombol_lanjut("Lanjut ke Tahap 3: Data Understanding", "3. Data Understanding")