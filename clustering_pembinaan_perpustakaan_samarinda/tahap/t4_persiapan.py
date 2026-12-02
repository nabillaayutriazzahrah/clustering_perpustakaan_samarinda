"""Tahap 4 - Data Preparation: penanganan data kotor, pemilihan atribut, normalisasi."""
import pandas as pd
import streamlit as st

from core import atribut as A
from core import penjelasan as J
from core import preparation as P
from core import ui
from tahap.t3_pemahaman import tebak_kolom_nama

INFO_BAWAAN = ["KATEGORI 1", "KATEGORI 2", "KECAMATAN", "KELURAHAN", "JENIS", "STATUS GEDUNG",
               "AKREDITASI SEKOLAH", "AKREDITASI_PERPUS_FINAL", "AKREDITASI PERPUSTAKAAN", "JUMLAH RUANGAN",
               "RATA-RATA KUNJUNGAN"]


def render():
    ui.judul("4. Data Preparation",
             "Membentuk atribut dari data olahan, menangani data kotor, dan menyamakan skala atribut. Semua dikerjakan "
             "pada salinan; file Excel tetap utuh. "
             "Hasil tahap ini dipakai bersama oleh K-Means dan Agglomerative.")
    data = ui.prasyarat("data", "Data belum dimuat. Selesaikan Tahap 2 terlebih dahulu.", "2. Data Acquisition")
    df_mentah = data["df"]
    if df_mentah.empty:  # file kosong: tidak ada yang bisa disiapkan
        st.warning("Data berisi 0 baris atau 0 kolom, sehingga belum ada yang bisa disiapkan. "
                   "Kembali ke Tahap 2 dan unggah file Excel yang berisi data.")
        ui.tombol_lanjut("Buka 2. Data Acquisition", "2. Data Acquisition")
        return
    mentah = P.butuh_transformasi(df_mentah)
    # Atribut turunan dihitung dari data mentah pada salinan; data yang diunggah tidak diubah.
    df = P.tambah_turunan(df_mentah)
    huruf = iter("ABCD")

    # ---- A. atribut ----
    st.subheader(f"{next(huruf)}. Atribut clustering")
    kandidat_nama = [c for c in df.columns if c not in P.kolom_kosong(df)]
    ui.jaga_pilihan("p_nama", tebak_kolom_nama(df), kandidat_nama)
    kol_nama = st.selectbox("Kolom identitas (nama lembaga)", kandidat_nama, key="p_nama", format_func=str)
    pilihan_fitur = [c for c in P.kolom_numerik(df) if c != kol_nama]
    ui.jaga_pilihan("p_fitur", [f for f in A.FITUR_BAWAAN if f in pilihan_fitur], pilihan_fitur, banyak=True)
    fitur = st.multiselect("Atribut clustering", pilihan_fitur, key="p_fitur", format_func=str)
    st.caption("Alasan pemilihan kelima atribut ada di Tahap 3, tab Data kotor."
               + (" Atribut bernama LOG_, NILAI_, dan GEDUNG_ dibentuk dari kolom data olahan pada bagian B."
                  if mentah else ""))
    for pesan in A.peringatan_fitur(df, fitur):
        ui.catatan(pesan, "peringatan")

    opsi_info = [c for c in df.columns if c not in P.kolom_kosong(df) and c != kol_nama and c not in fitur]
    info_awal = [c for c in INFO_BAWAAN if c in opsi_info]
    if "AKREDITASI_PERPUS_FINAL" in info_awal and "AKREDITASI PERPUSTAKAAN" in info_awal:
        info_awal.remove("AKREDITASI PERPUSTAKAAN")
    ui.jaga_pilihan("p_info", info_awal, opsi_info, banyak=True)
    with st.expander("Kolom keterangan untuk hasil akhir (sudah terisi otomatis)"):
        kol_info = st.multiselect("Kolom keterangan (tidak dipakai menghitung)", opsi_info, key="p_info",
                                  format_func=str)
        opsi_wilayah = ["(tidak ada)"] + [str(c) for c in kol_info]
        ui.jaga_pilihan("p_wilayah", next((c for c in opsi_wilayah if "kecamatan" in c.lower()), "(tidak ada)"),
                        opsi_wilayah)
        kol_wilayah = st.selectbox("Kolom wilayah untuk ringkasan per wilayah", opsi_wilayah, key="p_wilayah")

    # ---- B. pembentukan atribut dari data mentah ----
    if mentah:
        st.subheader(f"{next(huruf)}. Pembentukan atribut dari data olahan")
        st.write("Data olahan belum berisi kolom hasil hitungan, jadi atribut yang dipakai untuk clustering dibentuk di sini. "
                 "Sebelumnya langkah ini dihitung dengan rumus di Excel; sekarang dihitung di aplikasi dengan aturan "
                 "yang sama sehingga hasilnya bisa ditelusuri dan dipakai ulang untuk data mitra.")
        ui.tabel_rapi(P.tabel_transformasi(df_mentah), desimal=0)
        st.caption("Batas persentil 95 dihitung dari data yang terisi. Sel kosong tidak diisi pada langkah ini.")

    # ---- C. penanganan ----
    st.subheader(f"{next(huruf)}. Penanganan data kotor")
    st.write("Aturannya: atribut **angka** yang kosong di data asli → baris dihapus, karena nilainya tidak diketahui. "
             "Atribut **kategori** yang kosong → diisi **modus** (nilai terbanyak). Median tidak dipakai.")
    rencana = P.rencana_penanganan(df, fitur) if fitur else pd.DataFrame()
    curiga = A.data_mencurigakan(df)
    baris = [r.to_dict() for _, r in rencana.iterrows()] if len(rencana) else []
    baris = [{"Temuan": f"Nilai kosong {r['Data asli']}", "Jumlah": r["Kosong"], "Penanganan": r["Penanganan"],
              "Alasan": r["Alasan"]} for r in baris]
    baris.append({"Temuan": "Data duplikat", "Jumlah": int(df.duplicated().sum()),
                  "Penanganan": "Hapus baris" if df.duplicated().any() else "Tidak ada",
                  "Alasan": "Baris yang sama persis hanya disimpan satu."})
    n_tv, n_koor = A.jumlah_tidak_valid(df), A.koordinat_tidak_baku(data.get("koordinat"))
    baris.append({"Temuan": "Nilai tidak valid", "Jumlah": n_tv + n_koor,
                  "Penanganan": ("Koordinat dibaca ulang" if n_koor else "Tidak ada") if n_tv == 0
                  else "Periksa ke sumber Excel",
                  "Alasan": "Tidak ada '?', '-', angka negatif, atau kode di luar daftar."
                  + (f" {n_koor} sel koordinat ditulis dengan koma/spasi; dibaca ulang tanpa mengubah angkanya."
                     if n_koor else "")})
    if len(curiga):
        baris.append({"Temuan": "Data mencurigakan", "Jumlah": len(curiga), "Penanganan": "Dipertahankan",
                      "Alasan": ("Nilai yang terlalu besar dibatasi pada persentil 95 (bagian B). " if mentah
                                 else "Nilai yang terlalu besar sudah dibatasi (persentil 95). ")
                                + "Nilai 0 belum tentu salah; perlu dikonfirmasi ke Dinas, jadi tidak diubah."})
    ui.tabel_rapi(pd.DataFrame(baris), desimal=0)
    dasar = P.dasar_penanganan(df, fitur) if fitur else []
    if dasar:
        st.markdown("##### Dasar penanganan nilai kosong")
        st.write("Ada tiga cara menangani sel kosong: diisi median, diisi modus (nilai terbanyak), atau barisnya "
                 "dihapus. Median tidak dipakai. Untuk setiap atribut, modus diperiksa dulu: jika modusnya jelas dan "
                 "masuk akal, sel kosong diisi modus; jika tidak, barisnya dihapus.")
        for asal, kalimat in dasar:
            st.markdown(f"**{asal}**")
            for k_ in kalimat:
                st.markdown(f"- {k_}")

    # ---- D. normalisasi ----
    st.subheader(f"{next(huruf)}. Normalisasi: Z-score")
    ui.kartu_penjelasan(J.NORMALISASI)
    st.caption("Tidak ada pilihan normalisasi lain. Data hasil normalisasi ini dipakai sama persis oleh K-Means dan "
               "Agglomerative.")

    st.divider()
    if st.button("Siapkan data", type="primary"):
        if len(fitur) < 2:
            st.error("Pilih minimal 2 atribut clustering.")
        else:
            try:
                prep = P.siapkan_data(df, kol_nama, fitur, kol_info, data.get("koordinat"))
                prep["n_awal"] = len(df_mentah)
                prep["kol_wilayah"] = next((c for c in kol_info if str(c) == kol_wilayah), None)
                ui.hapus_hasil_mulai_dari("prep")
                st.session_state["prep"] = prep
            except ValueError as e:
                st.error(str(e))

    prep = st.session_state.get("prep")
    if prep:
        _tampil_hasil(prep)


def _tampil_hasil(prep):
    a, b, c = st.columns(3)
    a.metric("Data awal", ui.angka_id(prep["n_awal"]))
    b.metric("Baris dihapus", prep["n_awal"] - len(prep["info"]))
    c.metric("Data siap di-cluster", ui.angka_id(len(prep["info"])))
    ui.tabel_rapi(prep["log"], desimal=0)
    st.caption("Jika pilihan di atas diubah, klik 'Siapkan data' lagi.")

    t1, t2, t3 = st.tabs(["Baris yang dihapus", "Data siap", "Data setelah normalisasi"])
    with t1:
        if len(prep["dibuang"]):
            kol = ["ID_Baris_Asli", prep["kol_nama"], "Alasan_Dihapus"]
            ui.tabel_rapi(prep["dibuang"][kol], desimal=0)
            st.caption("ID_Baris_Asli = nomor baris di file Excel.")
        else:
            st.write("Tidak ada baris yang dihapus.")
    with t2:
        ui.tabel(pd.concat([prep["info"].reset_index(drop=True), prep["fitur"].reset_index(drop=True)], axis=1),
                 tinggi=380)
    with t3:
        norm = pd.DataFrame(prep["X"], columns=prep["nama_fitur"])
        norm.insert(0, "Nama", prep["info"]["Nama"].values)
        ui.tabel(norm, tinggi=380)
    ui.tombol_lanjut("Lanjut ke Tahap 5: Data Clustering (A. K-Means)", ui.SUB_KMEANS)
