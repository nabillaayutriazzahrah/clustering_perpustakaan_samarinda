"""Tahap 3 - Data Understanding: atribut, statistik sesuai jenis, EDA, dan data kotor."""
import pandas as pd
import streamlit as st

from core import atribut as A
from core import istilah
from core import perbandingan as B
from core import preparation as P
from core import ui

JENIS_EDA = {"Numerik": A.NUMERIK, "Biner (0/1)": A.BINER, "Kode akreditasi": A.KODE, "Kategori": A.KATEGORI}


def tebak_kolom_nama(df):
    kandidat = [c for c in df.columns if c not in P.kolom_kosong(df)]
    identitas = [c for c in kandidat if A.jenis(df, c) == A.IDENTITAS]
    if not kandidat:  # data kosong
        return None
    return identitas[0] if identitas else next((c for c in kandidat if "nama" in str(c).lower()), kandidat[0])


def fitur_terpilih(df):
    """Atribut clustering. Jika atributnya belum dibentuk, yang ditampilkan adalah kolom asalnya di data olahan."""
    return A.kolom_mentah_fitur(df, st.session_state.get("p_fitur") or A.FITUR_BAWAAN)


def render():
    ui.judul("3. Data Understanding",
             "Mengenali isi data sebelum diolah. Tidak ada data yang diubah di tahap ini.")
    data = ui.prasyarat("data", "Data belum dimuat. Selesaikan Tahap 2 terlebih dahulu.", "2. Data Acquisition")
    df = data["df"]
    per_jenis = A.kolom_per_jenis(df)
    fitur = fitur_terpilih(df)

    a, b, c = st.columns(3)
    a.metric("Baris data lembaga", ui.angka_id(len(df)))
    b.metric("Jumlah kolom (atribut)", df.shape[1])
    c.metric("Atribut clustering", len(fitur))
    if P.butuh_transformasi(df):
        ui.catatan("**Data yang dibaca adalah data olahan yang belum dibersihkan.** Belum ada kolom hasil hitungan di "
                   "dalamnya. Pembatasan nilai ekstrem, skala log, dan kode akreditasi baru dibuat di Tahap 4 "
                   "(Data Preparation).")

    nama_tab = ["Atribut dan tipe data", "Statistik deskriptif", "Visualisasi (EDA)", "Data kotor",
                "Data asli vs olahan"]
    ui.petunjuk_tab(nama_tab)
    tab1, tab2, tab3, tab4, tab5 = st.tabs(ui.label_tab(nama_tab))
    with tab1:
        ui.judul_tab("1. Atribut dan tipe data", "Daftar seluruh kolom pada data, jenisnya, dan arti nilainya.")
        _tab_atribut(df)
    with tab2:
        ui.judul_tab("2. Statistik deskriptif", "Ukuran statistik dipilih sesuai jenis atribut.")
        _tab_statistik(df, per_jenis)
    with tab3:
        ui.judul_tab("3. Visualisasi (EDA)", "Grafik sebaran setiap atribut, sesuai jenisnya.")
        _tab_visual(df, per_jenis)
    with tab4:
        ui.judul_tab("4. Data kotor dan pemilihan atribut",
                     "Temuan data kotor, lalu alasan memilih atribut clustering dari seluruh kolom.")
        _tab_data_kotor(df, data, fitur)
    with tab5:
        ui.judul_tab("5. Perbandingan data asli dan data olahan",
                     "Apa saja yang diperbaiki dari data asli perpustakaan sampai menjadi data olahan (Data Cluster Pembinaan).")
        _tab_banding(data)

    st.divider()
    ui.tombol_lanjut("Lanjut ke Tahap 4: Data Preparation", "4. Data Preparation")


def _tab_atribut(df):
    ui.tabel_rapi(A.profil_atribut(df), pendek=["Atribut"], tinggi=560, desimal=0)
    kosong = [A.label_kolom(df, c) for c in df.columns if A.tanpa_judul(c) and df[c].isna().all()]
    if kosong:
        st.caption(f"Jumlah kolom {df.shape[1]} termasuk {', '.join(kosong)}: kolom kosong di Excel yang ikut "
                   "terbaca. Kolom ini tidak berisi data dan tidak dipakai.")
    if A.cari_kolom(df, "KUNJUNGAN_DIBATASI"):
        ui.catatan("**Atribut kunjungan.** RATA-RATA KUNJUNGAN adalah data asli. KUNJUNGAN_DIBATASI adalah rata-rata "
                   "kunjungan yang sudah dibersihkan (bukan jumlah kunjungan total). LOG_KUNJUNGAN adalah versi "
                   "logaritmanya, dan inilah yang dipakai untuk clustering.")


def _tab_statistik(df, per_jenis):
    st.markdown("##### A. Atribut numerik")
    st.caption("Rata-rata, simpangan baku, kuartil, dan median hanya untuk atribut yang berupa jumlah.")
    ui.tabel_rapi(A.statistik_numerik(df, per_jenis[A.NUMERIK]), pendek=["Atribut"], desimal={"Terisi": 0} | {
        c: 2 for c in ["Rata-rata", "Simpangan baku", "Minimum", "Kuartil 1", "Median", "Kuartil 3", "Maksimum"]})

    biner = [c for c in per_jenis[A.BINER] if A.kunci(c) not in A.TIDAK_DITAMPILKAN_DI_STATISTIK]
    if biner:
        st.markdown("##### B. Atribut biner (0/1)")
        st.caption("Angka 0 dan 1 hanya menandai ya/tidak, jadi yang dihitung adalah jumlah dan persentasenya.")
        ui.tabel_rapi(A.statistik_biner(df, biner))
        
    if per_jenis[A.KODE]:
        st.markdown("##### C. Kode akreditasi")
        st.caption("Arti kode dari rumus Excel: A = 3, B = 2, C = 1, belum terakreditasi = 0. Kode menunjukkan "
                   "peringkat, bukan jumlah, jadi yang dihitung adalah frekuensinya.")
        kolom = st.columns(len(per_jenis[A.KODE]))
        for wadah, c in zip(kolom, per_jenis[A.KODE]):
            with wadah:
                st.markdown(f"**{c}**")
                ui.tabel_rapi(A.statistik_kode(df, c), desimal=0)
                m = A.modus_kode(df, c)
                st.caption(f"Paling banyak: {m['Kode']} = {m['Arti']} ({istilah.angka(m['Persen'], 1)}%).")


def _tab_visual(df, per_jenis):
    opsi = {nama: [c for c in per_jenis[j] if A.kunci(c) not in A.TIDAK_DITAMPILKAN_DI_STATISTIK]
            for nama, j in JENIS_EDA.items()}
    opsi = {k: v for k, v in opsi.items() if v}
    if not opsi:
        st.info("Belum ada atribut yang bisa digambarkan karena data berisi 0 baris atau 0 kolom.")
        return
    ui.jaga_pilihan("p_eda_jenis", list(opsi)[0], list(opsi))
    jenis_label = st.radio("Jenis atribut", list(opsi), key="p_eda_jenis", horizontal=True)
    daftar = opsi[jenis_label]
    ui.jaga_pilihan(f"p_eda_{jenis_label}", next((c for c in A.FITUR_BAWAAN if c in daftar), daftar[0]), daftar)
    pilih = st.selectbox("Pilih atribut", daftar, key=f"p_eda_{jenis_label}")
    j = JENIS_EDA[jenis_label]
    if j == A.NUMERIK:
        ui.grafik_numerik(df, pilih)
    elif j == A.BINER:
        ui.grafik_biner(df, pilih)
    elif j == A.KODE:
        ui.grafik_kode(df, pilih)
    else:
        ui.grafik_kategori(df, pilih)


def _tab_data_kotor(df, data, fitur):
    kol_nama = tebak_kolom_nama(df)
    kosong = [c for c in df.columns if df[c].isna().any() and A.jenis(df, c) not in (A.KOSONG, A.KONSTANTA)]
    n_dup = int(df.duplicated().sum())
    n_nama = int(P.normalisasi_nama(df[kol_nama]).duplicated().sum()) if kol_nama is not None else 0
    n_tidak_valid = A.jumlah_tidak_valid(df)
    curiga = A.data_mencurigakan(df)
    rincian_tv = "Tidak ada sel berisi '?', '-', angka negatif, atau kode di luar daftar."
    n_koor = A.koordinat_tidak_baku(data.get("koordinat"))
    if n_koor:
        rincian_tv += (f" Di sheet koordinat ada {n_koor} sel yang ditulis tidak baku (koma desimal atau spasi); "
                       "dibaca ulang tanpa mengubah angkanya.")
        n_tidak_valid += n_koor
    ringkas = pd.DataFrame([
        {"Pemeriksaan": "Nilai kosong", "Ditemukan": int(df[kosong].isna().sum().sum()),
         "Rincian": ", ".join(f"{c} ({int(df[c].isna().sum())})" for c in kosong) or "Tidak ada"},
        {"Pemeriksaan": "Data duplikat", "Ditemukan": n_dup + n_nama,
         "Rincian": f"Baris sama persis: {n_dup}. Nama lembaga ganda: {n_nama}."},
        {"Pemeriksaan": "Nilai tidak valid", "Ditemukan": n_tidak_valid, "Rincian": rincian_tv},
        {"Pemeriksaan": "Data mencurigakan", "Ditemukan": len(curiga),
         "Rincian": "; ".join(f"{t}: {n}" for t, n in curiga["Temuan"].value_counts().items()) or "Tidak ada"},
    ])
    ui.tabel_rapi(ringkas, desimal=0)
    kosong_semua = P.kolom_kosong(df)
    if kosong_semua:
        st.caption(f"Kolom {', '.join(A.label_kolom(df, c) for c in kosong_semua)} kosong seluruhnya dan tidak "
                   "dipakai.")
    if len(curiga):
        st.markdown("**Data mencurigakan**")
        ui.tabel_rapi(curiga, desimal=0, tinggi=320)
        if P.butuh_transformasi(df):
            st.caption("Data ini tidak dihapus. Nilai kunjungan dan ruangan yang terlalu besar akan dibatasi di "
                       "Tahap 4 (persentil 95). Nilai yang sangat tidak wajar perlu dikonfirmasi ke Dinas.")
        else:
            st.caption("Data ini tidak dihapus. Nilai kunjungan dan ruangan yang terlalu besar sudah dibatasi "
                       "(persentil 95). Nilai yang sangat tidak wajar perlu dikonfirmasi ke Dinas.")

    st.markdown(f"##### Mengapa hanya {len(fitur)} dari {df.shape[1]} atribut yang dipakai?")
    st.write(f"Tidak semua kolom dipakai. Sebuah atribut dipakai untuk clustering jika memenuhi tiga syarat: "
             "(1) menggambarkan **kondisi perpustakaan** (bukan identitas, nama orang, atau lokasi), (2) berupa "
             "**angka** atau bisa dijadikan angka yang bisa dihitung jaraknya, dan (3) **tidak mengulang** "
             "informasi atribut lain. "
             f"Tabel berikut mengelompokkan {df.shape[1]} kolom menurut alasannya.")
    if df.shape[1] == 0:  # file kosong: belum ada kolom yang bisa dikelompokkan
        st.caption("Jumlah seluruh kelompok = 0 kolom, karena data tidak memiliki kolom.")
        return
    ringkas = A.ringkasan_pemilihan(df, fitur, kol_nama)
    ui.tabel_rapi(ringkas, desimal=0, sorot=list(ringkas["Kelompok"] == A.GRUP_ALASAN[0][0]))
    st.caption(f"Jumlah seluruh kelompok = {int(ringkas['Jumlah'].sum())} kolom. Nama lembaga hanya dipakai "
               "sebagai identitas untuk mengenali baris, tidak ikut dihitung.")
    st.markdown("**Rincian alasan per atribut**")
    ui.tabel_rapi(A.peran_atribut(df, fitur, kol_nama), pendek=["Atribut"], tinggi=620)


def _tab_banding(data):
    asli = data.get("asli")
    if asli is None:
        ui.catatan("Data asli belum dimasukkan. Di Tahap 2 bagian B, pilih sheet data asli (database) lalu muat ulang "
                   "data, supaya perbandingan bisa ditampilkan.", "peringatan")
        return
    try:
        h = B.banding(asli, data["df"])
    except ValueError as e:
        st.error(str(e))
        return
    r = h["ringkas"]
    a, b, c = st.columns(3)
    a.metric("Baris data asli", ui.angka_id(r["baris_asli"]))
    b.metric("Baris data olahan", ui.angka_id(r["baris_olahan"]))
    c.metric("Selisih baris", ui.angka_id(r["baris_asli"] - r["baris_olahan"]))
    d_, e_, f_ = st.columns(3)
    d_.metric("Lembaga yang cocok", ui.angka_id(r["cocok_sama"] + r["cocok_diperbaiki"]))
    e_.metric("Hanya ada di data asli", ui.angka_id(r["hanya_asli"]))
    f_.metric("Hanya ada di data olahan", ui.angka_id(r["hanya_olahan"]))
    ui.catatan(f"**Cara membandingkan:** setiap lembaga di data asli dicocokkan dengan data olahan lewat namanya. "
               f"{ui.angka_id(r['cocok_sama'])} lembaga namanya sama persis, dan {ui.angka_id(r['cocok_diperbaiki'])} "
               "lembaga namanya diperbaiki (salah ketik) tetapi masih dikenali. Setelah cocok, nilai pada sembilan "
               "kolom yang sama dibandingkan satu per satu. Data asli tidak diubah, dan pembersihan di Tahap 4 "
               "dikerjakan pada data olahan.")

    st.markdown("##### A. Nilai yang berbeda per kolom")
    st.caption("Sama = nilainya tidak berubah. Diisi = di data asli kosong atau '-', di data olahan sudah terisi. "
               "Diubah = nilainya diganti. Dikosongkan = di data asli ada, di data olahan kosong.")
    pk = h["per_kolom"]
    ui.tabel_rapi(pk, desimal=0, pendek=["Kolom"], persen=["Persen berbeda"])
    if pk["Berbeda"].sum():
        ui.grafik_perubahan(pk)
    if h["kolom_baru"]:
        st.caption(f"Kolom {', '.join(h['kolom_baru'])} hanya ada di data olahan dan tidak ada di data asli, jadi tidak "
                   "dibandingkan.")
    tanpa = [k for k in B.PETA_KOLOM if h["kolom_asli"].get(k) is None and k in data["df"].columns]
    if tanpa:
        st.caption(f"Kolom {', '.join(tanpa)} tidak ditemukan di data asli, jadi tidak dibandingkan.")

    st.markdown("##### B. Daftar nilai yang berbeda")
    pr = h["perubahan"]
    if len(pr):
        opsi = ["Semua kolom"] + [k for k in pk["Kolom"] if k in set(pr["Kolom"])]
        ui.jaga_pilihan("p_banding_kolom", "Semua kolom", opsi)
        pilih = st.selectbox("Tampilkan perubahan pada kolom", opsi, key="p_banding_kolom")
        tampil = pr if pilih == "Semua kolom" else pr[pr["Kolom"] == pilih]
        ui.tabel_rapi(tampil, desimal=0, tinggi=420, pendek=["Kolom", "Jenis perubahan"])
        st.caption(f"{ui.angka_id(len(tampil))} dari {ui.angka_id(len(pr))} nilai yang berbeda ditampilkan. "
                   "'Baris asli' dan 'Baris olahan' adalah nomor baris di Excel.")
    else:
        st.write("Tidak ada nilai yang berbeda pada lembaga yang cocok.")

    st.markdown("##### C. Lembaga yang tidak sama di kedua data")
    if len(h["nama_diperbaiki"]):
        st.markdown("**Nama yang diperbaiki** (dianggap lembaga yang sama)")
        ui.tabel_rapi(h["nama_diperbaiki"], desimal=0)
    if len(h["hanya_asli"]):
        st.markdown("**Hanya ada di data asli** (tidak ada di data olahan, jadi tidak ikut dikelompokkan)")
        ui.tabel_rapi(h["hanya_asli"], desimal=0)
    if len(h["hanya_olahan"]):
        st.markdown("**Hanya ada di data olahan** (tidak ditemukan di data asli)")
        ui.tabel_rapi(h["hanya_olahan"], desimal=0)
    if not (len(h["nama_diperbaiki"]) or len(h["hanya_asli"]) or len(h["hanya_olahan"])):
        st.write("Semua lembaga ada di kedua data dengan nama yang sama.")
