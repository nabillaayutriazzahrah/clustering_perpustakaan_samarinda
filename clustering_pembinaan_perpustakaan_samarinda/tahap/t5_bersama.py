"""Bagian Tahap 5 yang dipakai bersama oleh halaman 5A (K-Means) dan 5B (Agglomerative).

Kedua halaman memakai fungsi yang sama dengan data, atribut, normalisasi, dan aturan pemilihan K yang sama,
sehingga evaluasi keduanya konsisten dan mudah dibandingkan. Perbedaan hanya pada metodenya.
"""
import numpy as np
import pandas as pd
import streamlit as st

from core import clustering as C
from core import hasil as H
from core import istilah
from core import penjelasan as J
from core import ui


def _p(x):
    return f"{x:.1f}".replace(".", ",")


def _ukuran_teks(n, persen):
    return f"{n} ({_p(persen)}%)"


# ---------------------------------------------------------------- data dan parameter
def data_dan_parameter(prep, k_maks):
    """Ringkasan data dan parameter. Parameter kedua metode ditampilkan berdampingan agar terlihat konsisten."""
    X = prep["X"]
    a, b, c, d = st.columns(4)
    a.metric("Lembaga dikelompokkan", ui.angka_id(len(X)))
    b.metric("Atribut clustering", len(prep["nama_fitur"]))
    c.metric("Normalisasi", "Z-score")
    d.metric("K yang diuji", f"{C.K_MIN} sampai {k_maks}")

    cek = C.periksa_matriks(X)
    if cek["kosong"] or cek["tak_hingga"]:
        ui.catatan(f"**Pemeriksaan data gagal:** ada {cek['kosong']} nilai kosong dan {cek['tak_hingga']} nilai tak "
                   "hingga pada data siap-cluster. Ulangi Tahap 4.", "peringatan")
        st.stop()
    st.caption(f"Pemeriksaan data: matriks {cek['baris']} baris x {cek['kolom']} atribut, tidak ada nilai kosong atau "
               f"tak hingga. {cek['negatif']} sel bernilai negatif (nilai terkecil {istilah.angka(cek['minimum'], 2)}, "
               f"terbesar {istilah.angka(cek['maksimum'], 2)}); ini valid karena Z-score memberi nilai negatif pada "
               "data di bawah rata-rata, sehingga tidak diubah.")

    st.markdown("**Parameter yang dipakai (sama untuk kedua metode kecuali baris cara kerja)**")
    baris = [
        ("Data masukan", f"Hasil Tahap 4: {ui.angka_id(len(X))} baris, sidik data {prep['sidik']}",
         "Sama dengan K-Means (sidik data sama)"),
        ("Atribut", ", ".join(map(str, prep["nama_fitur"])), "Sama dengan K-Means"),
        ("Normalisasi", "Z-score", "Z-score (sama)"),
        ("Jarak", C.METRIK.capitalize(), C.METRIK.capitalize()),
        ("Rentang K yang diuji", f"K = {C.K_MIN} sampai {k_maks}", f"K = {C.K_MIN} sampai {k_maks}"),
        ("Cara kerja", f"n_init = {C.N_INIT}, random_state = {C.SEED}, inisialisasi k-means++",
         f"Linkage {C.LINKAGE}"),
        ("Dasar kandidat K", "Titik siku Elbow, ditambah satu K di kiri dan kanan",
         "Lonjakan jarak penggabungan, ditambah satu K di kiri dan kanan"),
        ("Syarat sebaran K", f"Cluster terkecil >= {C.BATAS_KECIL:.0f}% dan terbesar <= {C.BATAS_DOMINAN:.0f}% data",
         "Sama dengan K-Means"),
        ("Kriteria akhir", "Silhouette tertinggi dari K yang memenuhi syarat", "Sama dengan K-Means"),
    ]
    ui.tabel_rapi(pd.DataFrame(baris, columns=["Parameter", "K-Means", "Agglomerative"]), pendek=["Parameter"])


def kontrol_k(kunci_mode, kunci_k, nama):
    """Pilihan cara menentukan K sebelum tombol dijalankan. Mengembalikan (mode, k_manual).

    Otomatis = K terbaik dari hasil evaluasi (tidak ditampilkan sebelum tombol ditekan).
    """
    ui.awal(kunci_mode, "auto")
    ui.awal(kunci_k, 5)
    mode = st.radio(f"Jumlah cluster (K) untuk {nama}", ["auto", "manual"], key=kunci_mode, horizontal=True,
                    format_func=lambda m: "Otomatis: K terbaik dari hasil evaluasi (disarankan)" if m == "auto"
                    else "Pilih K sendiri")
    k_manual = None
    if mode == "manual":
        k_manual = st.number_input("K yang dipakai", 2, C.K_MAKS, key=kunci_k,
                                   help="Alasan memilih K sendiri perlu dicatat dalam laporan.")
    return mode, k_manual


# ---------------------------------------------------------------- label K
def judul_k(k, rek, terbaik):
    teks = f"K = {k}"
    if k == rek["rekomendasi"]:
        teks += " (rekomendasi)"
    elif k == terbaik and k not in rek["kandidat"]:
        teks += " (Silhouette tertinggi, bukan kandidat)"
    return teks


# ---------------------------------------------------------------- langkah: kandidat
def tabel_kandidat_ringkas(tabel, rek, ada_inertia):
    """Tabel kandidat K (siku/lonjakan dan K di sekitarnya)."""
    d = tabel[tabel["K"].isin(rek["kandidat"])].copy()
    d["Keterangan"] = ["Titik siku / lonjakan" if k == rek["acuan"] else "K di sekitar titik acuan" for k in d["K"]]
    kolom = ["K"] + (["Inertia", "Penurunan inertia (%)"] if ada_inertia else ["Jarak_Penggabungan"]) + ["Keterangan"]
    ui.tabel_rapi(d[kolom], desimal={"K": 0, "Inertia": 1, "Penurunan inertia (%)": 1, "Jarak_Penggabungan": 2},
                  persen=["Penurunan inertia (%)"], sorot=list(d["K"] == rek["acuan"]))


# ---------------------------------------------------------------- langkah: sebaran
def pemeriksaan_sebaran(prep, tabel, label_k, rek, nama, jenis_pusat):
    """Jumlah anggota, persentase, dan sebaran (PCA 2 dimensi) tiap K yang diperiksa."""
    daftar, terbaik = C.k_diperiksa(tabel, rek)
    if terbaik not in rek["kandidat"]:
        st.caption(f"K = {terbaik} bukan kandidat, tetapi ikut diperiksa karena Silhouette rata-ratanya paling tinggi, "
                   "agar terlihat mengapa K itu tidak dipilih.")
    ui.grafik_sebaran_kandidat({k: label_k[k] for k in daftar},
                               f"Sebaran anggota tiap cluster ({nama}): K = {', '.join(map(str, daftar))}")

    kolom_maks = max(daftar)
    baris = []
    for k in daftar:
        n = len(label_k[k])
        hitung = np.bincount(label_k[k])[1:]
        r = {"K": k}
        for c in range(1, kolom_maks + 1):
            r[f"Cluster {c}"] = _ukuran_teks(int(hitung[c - 1]), hitung[c - 1] / n * 100) if c <= k else ""
        r["Penilaian sebaran"] = istilah.penilaian_k(tabel, rek, k)[0].split("negatif. ", 1)[-1]
        baris.append(r)
    st.markdown("**Jumlah anggota dan persentase tiap cluster**")
    ui.tabel_rapi(pd.DataFrame(baris), desimal={"K": 0}, pendek=["K"])

    st.markdown("**Sebaran data setiap K (PCA 2 dimensi)**")
    pca = ui.koordinat_pca(prep)
    for i in range(0, len(daftar), 2):
        for wadah, k in zip(st.columns(2), daftar[i:i + 2]):
            with wadah:
                ui.grafik_sebaran(pca, ui.teks_cluster(label_k[k]), ui.teks_cluster(range(1, k + 1)),
                                  prep["info"]["Nama"], jenis_pusat, f"{judul_k(k, rek, terbaik)}: sebaran data (PCA)",
                                  tinggi=480)
    st.caption(istilah.KET_CENTROID.replace("**", ""))


# ---------------------------------------------------------------- langkah: silhouette
def pemeriksaan_silhouette(prep, tabel, label_k, rek, nama):
    """Silhouette Plot dan Silhouette Score tiap K yang diperiksa, lalu Silhouette Score semua K."""
    X = prep["X"]
    daftar, terbaik = C.k_diperiksa(tabel, rek)
    nilai_k = {k: C.nilai_silhouette(X, label_k[k]) for k in daftar}
    for i in range(0, len(daftar), 2):
        for wadah, k in zip(st.columns(2), daftar[i:i + 2]):
            with wadah:
                ui.grafik_silhouette_plot(nilai_k[k], label_k[k], f"{judul_k(k, rek, terbaik)}: Silhouette plot",
                                          tinggi=500)
    st.markdown("**Silhouette Score (rata-rata) tiap K yang diperiksa**")
    d = tabel.set_index("K").loc[daftar]
    ringkas = pd.DataFrame({
        "K": daftar,
        "Silhouette Score": [float(d.loc[k, "Silhouette"]) for k in daftar],
        "Tafsir": [istilah.tafsir_silhouette(float(d.loc[k, "Silhouette"])) for k in daftar],
        "Anggota negatif": [int((nilai_k[k] < 0).sum()) for k in daftar],
        "Silhouette terendah": [float(nilai_k[k].min()) for k in daftar],
    })
    ui.tabel_rapi(ringkas, desimal={"K": 0, "Silhouette Score": 3, "Anggota negatif": 0, "Silhouette terendah": 3},
                  sorot=list(ringkas["K"] == rek["rekomendasi"]), pendek=["K"])
    st.markdown("**Silhouette Score untuk seluruh K yang diuji**")
    ui.grafik_silhouette_k(tabel, rek, f"Silhouette Score {nama} untuk setiap K")
    st.caption("Batang oranye = K yang punya cluster di bawah 5% data. Batang biru tua = K rekomendasi. "
               "Silhouette tertinggi bisa berada pada K yang sebarannya timpang, karena itu tidak dipakai sendirian.")


# ---------------------------------------------------------------- langkah: penentuan K
def _keputusan(k, tabel, rek):
    d = tabel.set_index("K").loc[k]
    if k == rek["rekomendasi"]:
        return "Dipilih (rekomendasi)"
    if k not in rek["kandidat"]:
        return "Bukan kandidat (hanya pembanding)"
    if d["Persen terkecil"] < C.BATAS_KECIL:
        return f"Gugur: ada cluster < {C.BATAS_KECIL:.0f}%"
    if d["Persen terbesar"] > C.BATAS_DOMINAN and rek["seimbang"]:
        return f"Sebaran timpang: cluster terbesar > {C.BATAS_DOMINAN:.0f}%"
    return "Memenuhi syarat, Silhouette lebih rendah" if not rek["masih_timpang"] else \
        "Silhouette lebih rendah (sebaran sama-sama timpang)"


def tabel_pembanding_k4_k5(tabel, ada_inertia):
    """Perbandingan langsung K = 4 dan K = 5 dari angka hasil perhitungan (catatan dosen)."""
    if 4 not in set(tabel["K"]) or 5 not in set(tabel["K"]):
        return
    t = tabel.set_index("K")
    a, b = t.loc[4], t.loc[5]

    def banding(nilai_a, nilai_b, lebih_besar_baik):
        if abs(nilai_a - nilai_b) < 1e-9:
            return "Sama"
        return "K = 4" if (nilai_a > nilai_b) == lebih_besar_baik else "K = 5"

    baris = [
        ("Silhouette Score", istilah.angka(a["Silhouette"]), istilah.angka(b["Silhouette"]),
         banding(a["Silhouette"], b["Silhouette"], True), "Makin besar makin baik"),
        ("Anggota silhouette negatif", f"{int(a['Silhouette negatif'])}", f"{int(b['Silhouette negatif'])}",
         banding(a["Silhouette negatif"], b["Silhouette negatif"], False), "Makin sedikit makin baik"),
        ("Cluster terbesar", _ukuran_teks(int(a["Anggota terbesar"]), a["Persen terbesar"]),
         _ukuran_teks(int(b["Anggota terbesar"]), b["Persen terbesar"]),
         banding(a["Persen terbesar"], b["Persen terbesar"], False),
         f"Makin kecil makin merata (batas {C.BATAS_DOMINAN:.0f}%)"),
        ("Cluster terkecil", _ukuran_teks(int(a["Anggota terkecil"]), a["Persen terkecil"]),
         _ukuran_teks(int(b["Anggota terkecil"]), b["Persen terkecil"]),
         banding(a["Persen terkecil"], b["Persen terkecil"], True),
         f"Makin besar makin aman (batas {C.BATAS_KECIL:.0f}%)"),
    ]
    if ada_inertia:
        baris.append(("Inertia", istilah.angka(a["Inertia"], 1), istilah.angka(b["Inertia"], 1), "-",
                      "Selalu turun bila K naik, jadi tidak dipakai untuk memilih antara dua K"))
    ui.tabel_rapi(pd.DataFrame(baris, columns=["Ukuran", "K = 4", "K = 5", "Lebih baik", "Cara membaca"]),
                  pendek=["Ukuran"])


def penentuan_k(tabel, rek, k_dipakai, ada_inertia, nama_acuan):
    """Aturan, tabel keputusan, perbandingan K = 4 dan K = 5, dan alasan singkat pemilihan K."""
    daftar, terbaik = C.k_diperiksa(tabel, rek)
    ui.catatan(J.ATURAN_K)

    t = tabel.set_index("K")
    baris = []
    for k in daftar:
        r = t.loc[k]
        baris.append({"K": k, "Silhouette": float(r["Silhouette"]), "Anggota negatif": int(r["Silhouette negatif"]),
                      "Cluster terkecil": _ukuran_teks(int(r["Anggota terkecil"]), r["Persen terkecil"]),
                      "Cluster terbesar": _ukuran_teks(int(r["Anggota terbesar"]), r["Persen terbesar"]),
                      f"Terkecil >= {C.BATAS_KECIL:.0f}%": "Ya" if r["Persen terkecil"] >= C.BATAS_KECIL else "Tidak",
                      f"Terbesar <= {C.BATAS_DOMINAN:.0f}%": "Ya" if r["Persen terbesar"] <= C.BATAS_DOMINAN
                      else "Tidak",
                      "Keputusan": _keputusan(k, tabel, rek)})
    st.markdown("**Tabel keputusan**")
    ui.tabel_rapi(pd.DataFrame(baris), desimal={"K": 0, "Silhouette": 3, "Anggota negatif": 0},
                  sorot=[k == rek["rekomendasi"] for k in daftar], pendek=["K"])

    if 4 in set(tabel["K"]) and 5 in set(tabel["K"]):
        st.markdown("**Perbandingan langsung K = 4 dan K = 5** (K = 4 dinilai kurang merata dan memiliki nilai negatif)")
        tabel_pembanding_k4_k5(tabel, ada_inertia)

    st.markdown("**Alasan pemilihan K**")
    for kalimat in istilah.alasan_pemilihan_k(tabel, rek, int(k_dipakai), nama_acuan):
        st.markdown(f"- {kalimat}")


# ---------------------------------------------------------------- hasil
def _sebaran_hasil(label):
    u = C.tabel_ukuran_cluster(label)
    kecil, besar = u.loc[u["Persen"].idxmin()], u.loc[u["Persen"].idxmax()]
    kalimat = (f"Cluster terkecil: Cluster {int(kecil['Cluster'])} dengan {int(kecil['Jumlah anggota'])} anggota "
               f"({_p(kecil['Persen'])}%). Cluster terbesar: Cluster {int(besar['Cluster'])} dengan "
               f"{int(besar['Jumlah anggota'])} anggota ({_p(besar['Persen'])}%).")
    masalah = []
    if kecil["Persen"] < C.BATAS_KECIL:
        masalah.append(f"ada cluster di bawah {C.BATAS_KECIL:.0f}% data")
    if besar["Persen"] > C.BATAS_DOMINAN:
        masalah.append(f"ada cluster di atas {C.BATAS_DOMINAN:.0f}% data")
    if masalah:
        return kalimat + " Sebaran masih timpang: " + " dan ".join(masalah) + ".", "peringatan"
    return kalimat + " Sebaran memenuhi kedua syarat (tidak ada cluster terlalu kecil atau terlalu dominan).", "hasil"


def tampil_hasil(prep, label, k, nama, jenis_pusat):
    """Hasil clustering: sebaran, silhouette, PCA, centroid, dan tabel anggota. Hanya dipanggil setelah tombol ditekan."""
    X = prep["X"]
    nilai = C.nilai_silhouette(X, label)
    urut = ui.teks_cluster(range(1, k + 1))
    teks = ui.teks_cluster(label)
    kalimat, jenis = _sebaran_hasil(label)
    ui.catatan(kalimat, jenis)

    kiri, kanan = st.columns(2)
    with kiri:
        ui.grafik_jumlah(teks, urut, f"Jumlah anggota tiap cluster ({nama}, K = {k})")
    with kanan:
        ui.grafik_silhouette_plot(nilai, label, f"Silhouette plot hasil {nama} (K = {k})", tinggi=420)
    st.markdown("**Ringkasan tiap cluster**")
    ui.tabel_rapi(C.ringkasan_silhouette(nilai, label), desimal={"Silhouette rata-rata": 3, "Silhouette terendah": 3,
                  "Cluster": 0, "Jumlah anggota": 0, "Anggota negatif": 0})
    pca = ui.koordinat_pca(prep)
    ui.grafik_sebaran(pca, teks, urut, prep["info"]["Nama"], jenis_pusat,
                      f"Sebaran hasil {nama} (PCA 2 dimensi, {istilah.angka((pca[1][0] + pca[1][1]) * 100, 0)}% "
                      "variasi data terwakili)")
    st.caption(istilah.KET_CENTROID.replace("**", ""))

    c_asli, c_std = C.hitung_centroid(prep["fitur"], prep["Z"], label, prep["nama_fitur"])
    judul_pusat = "Centroid K-Means" if jenis_pusat == "centroid" else "Pusat cluster Agglomerative (rata-rata anggota)"
    st.markdown(f"**{judul_pusat}, satuan asli** (rata-rata nilai atribut anggota cluster)")
    ui.tabel_rapi(c_asli, desimal={c: 3 for c in prep["nama_fitur"]} | {"Cluster": 0, "Jumlah_Anggota": 0})
    st.caption(istilah.KET_RATA_BINER)
    st.markdown(f"**{judul_pusat}, terstandarisasi** (0 = rata-rata seluruh data; positif = di atas rata-rata)")
    ui.tabel_rapi(c_std, desimal={c: 2 for c in prep["nama_fitur"]} | {"Cluster": 0, "Jumlah_Anggota": 0})

    st.markdown("**Anggota tiap cluster**")
    anggota = pd.concat([prep["info"].reset_index(drop=True), prep["fitur"].reset_index(drop=True)], axis=1)
    anggota["Cluster"] = label
    anggota["Silhouette"] = nilai.round(3)
    opsi = ["Semua"] + list(range(1, k + 1))
    kunci = f"p_filter_{nama}"
    ui.jaga_pilihan(kunci, "Semua", opsi)
    pilih = st.selectbox("Tampilkan cluster", opsi, key=kunci)
    tampil = anggota if pilih == "Semua" else anggota[anggota["Cluster"] == pilih]
    st.caption(f"{len(tampil)} data ditampilkan.")
    ui.tabel(tampil, tinggi=340)
    st.download_button(f"Unduh anggota cluster {nama} (CSV)", H.ke_csv(anggota),
                       file_name=f"anggota_cluster_{nama.lower().replace('-', '')}.csv", mime="text/csv",
                       key=f"unduh_{nama}")


def cek_konsistensi(prep):
    km, ag = st.session_state.get("km_hasil"), st.session_state.get("ag_hasil")
    if km and ag:
        sama = km["sidik"] == ag["sidik"] == prep["sidik"]
        st.caption("K-Means dan Agglomerative memakai data dan normalisasi yang sama." if sama else
                   "Peringatan: data yang dipakai kedua metode berbeda. Jalankan ulang keduanya.")


def ambil_prep():
    return ui.prasyarat("prep", "Data belum disiapkan. Selesaikan Tahap 4 (Data Preparation) terlebih dahulu.",
                        "4. Data Preparation")
