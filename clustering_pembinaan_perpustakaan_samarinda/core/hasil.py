"""Menyusun tabel hasil akhir dan berkas unduhan (Excel & CSV).

Tidak ada penggabungan (ensemble). K-Means dan Agglomerative dibandingkan, lalu satu metode dipilih
sebagai acuan status. Kedua label tetap disimpan agar bisa ditelusuri.
"""
import io
import re
import sys
from datetime import datetime

import numpy as np
import pandas as pd
import sklearn
from openpyxl.styles import Font

from . import istilah
from .clustering import hitung_centroid, nama_status, nilai_silhouette, ringkasan_silhouette, tabel_silang
from .clustering import BATAS_DOMINAN, BATAS_KECIL, K_MAKS, K_MIN, METRIK
from .preparation import NAMA_NORMALISASI

KOLOM_AKHIR = "Cluster_Akhir"


def label_acuan(kl, acuan):
    return kl["km"] if acuan == "K-Means" else kl["agglo"]


def k_acuan(kl, acuan):
    """Jumlah cluster pada metode acuan."""
    return kl["k_km"] if acuan == "K-Means" else kl["k_ag"]


def susun_hasil(prep, kl, acuan):
    """Tabel hasil akhir: satu baris per data, dapat ditelusuri ke baris Excel asli.

    Jumlah cluster tiap metode bisa berbeda; status mengikuti K masing-masing metode.
    """
    df = prep["info"].copy()
    for c in prep["nama_fitur"]:
        df[c] = prep["fitur"][c].values
    k = k_acuan(kl, acuan)
    s_km, s_ag, status = nama_status(kl["k_km"]), nama_status(kl["k_ag"]), nama_status(k)
    label = label_acuan(kl, acuan)
    df["Cluster_KMeans"] = kl["km"]
    df["Status_KMeans"] = [s_km[i] for i in kl["km"]]
    df["Cluster_Agglomerative"] = kl["agglo"]
    df["Status_Agglomerative"] = [s_ag[i] for i in kl["agglo"]]
    df[KOLOM_AKHIR] = label
    df["Status"] = [status[i] for i in label]
    df["Metode_Acuan"] = acuan
    df["Silhouette_Anggota"] = np.round(nilai_silhouette(prep["X"], label), 4)
    c_std = hitung_centroid(prep["fitur"], prep["Z"], label, prep["nama_fitur"])[1]
    analisis = istilah.analisis_status(c_std, prep["nama_fitur"], k, status)
    df["Penyebab_Status"] = [analisis[i][0] for i in label]
    df["Saran_Tindak_Lanjut"] = [analisis[i][1] for i in label]
    if kl["k_km"] == kl["k_ag"]:
        df["Kesesuaian_Metode"] = np.where(np.asarray(kl["km"]) == np.asarray(kl["agglo"]),
                                           "Sama di kedua metode", "Berbeda antar metode")
    else:
        df["Kesesuaian_Metode"] = "Tidak dibandingkan per nomor (K berbeda)"
    return df


def profil_cluster(hasil, nama_fitur, k, kolom=KOLOM_AKHIR):
    status = nama_status(k)
    g = hasil.groupby(kolom)
    profil = g[nama_fitur].mean().round(3)
    profil.insert(0, "Jumlah_Anggota", g.size())
    profil.insert(1, "Persen", (g.size() / len(hasil) * 100).round(1))
    profil.insert(0, "Status", [status[i] for i in profil.index])
    return profil.reset_index().rename(columns={kolom: "Cluster"})


def ringkasan_wilayah(hasil, kol_wilayah, k, kolom=KOLOM_AKHIR):
    if not kol_wilayah or kol_wilayah not in hasil.columns:
        return None
    status = nama_status(k)
    t = pd.crosstab(hasil[kol_wilayah], hasil[kolom])
    t = t.reindex(columns=range(1, k + 1), fill_value=0)
    t.columns = [status[i] for i in t.columns]
    t["Total"] = t.sum(axis=1)
    return t.reset_index()


def kamus_kolom(hasil, nama_fitur):
    arti = {
        "ID_Baris_Asli": "Nomor baris pada file Excel sumber (baris 1 = judul kolom). Dipakai untuk menelusuri data.",
        "Nama": "Nama lembaga.",
        "Latitude": "Garis lintang (dari sheet koordinat).",
        "Longitude": "Garis bujur (dari sheet koordinat).",
        "Cluster_KMeans": "Nomor cluster hasil K-Means (1 = nilai atribut terendah).",
        "Status_KMeans": "Nama status cluster K-Means.",
        "Cluster_Agglomerative": "Nomor cluster hasil Agglomerative Clustering (1 = terendah).",
        "Status_Agglomerative": "Nama status cluster Agglomerative.",
        KOLOM_AKHIR: "NOMOR CLUSTER AKHIR, diambil dari metode acuan (lihat Metode_Acuan). Gunakan kolom ini untuk website.",
        "Status": "Nama status cluster akhir. Arti dan acuannya ada pada sheet ARTI_STATUS.",
        "Metode_Acuan": "Metode yang dipakai sebagai acuan status (dipilih dari perbandingan K-Means dan Agglomerative).",
        "Silhouette_Anggota": "Nilai silhouette lembaga ini pada metode acuan (-1 sampai 1; negatif = kurang pas di clusternya).",
        "Penyebab_Status": "Alasan cluster ini berada di status tersebut (dibanding rata-rata seluruh lembaga).",
        "Saran_Tindak_Lanjut": "Saran awal tindakan Dinas sesuai status (bukan keputusan; perlu ditinjau Dinas).",
        "Kesesuaian_Metode": "Apakah K-Means dan Agglomerative menempatkan lembaga ini di nomor cluster yang sama "
                             "(hanya dibandingkan bila K kedua metode sama).",
    }
    baris = []
    for c in hasil.columns:
        if c in arti:
            ket = arti[c]
        elif c in nama_fitur:
            ket = "Atribut yang dipakai untuk clustering (nilai asli, belum dinormalisasi)."
        else:
            ket = "Keterangan tambahan dari data sumber."
        baris.append({"Kolom": c, "Keterangan": ket})
    return pd.DataFrame(baris)


def tabel_parameter(data, prep, kl, acuan, alasan_acuan=""):
    baris = [
        ("Waktu proses", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        ("File sumber", data.get("nama_file", "-")),
        ("Sheet data olahan (dipakai clustering)", data.get("sheet", "-")),
        ("Sheet data asli (pembanding)", data.get("sheet_asli") or "-"),
        ("Jumlah baris data asli dari perpustakaan", len(data["asli"]) if data.get("asli") is not None else "-"),
        ("Jumlah baris data olahan", len(data["df"])),
        ("Jumlah baris yang dihapus saat persiapan", len(data["df"]) - len(prep["info"])),
        ("Jumlah baris yang diproses", len(prep["info"])),
        ("Kolom nama", prep["kol_nama"]),
        ("Atribut clustering", ", ".join(map(str, prep["nama_fitur"]))),
        ("Normalisasi (sama untuk kedua metode)", NAMA_NORMALISASI),
        ("Sidik data masukan (sama untuk kedua metode)", prep["sidik"]),
        ("Rentang K yang diuji", f"K = {K_MIN} sampai {K_MAKS}"),
        ("Jarak (sama untuk kedua metode)", METRIK),
        ("Jumlah cluster (K) K-Means", kl["k_km"]),
        ("Jumlah cluster (K) Agglomerative", kl["k_ag"]),
        ("K-Means", f"n_init={kl['n_init']}, random_state={kl['seed']}, inisialisasi k-means++"),
        ("Agglomerative", f"linkage={kl['linkage']}, jarak {METRIK}"),
        ("Syarat sebaran K", f"cluster terkecil >= {BATAS_KECIL:.0f}% data, cluster terbesar <= {BATAS_DOMINAN:.0f}% data"),
        ("Metode acuan status", acuan),
        ("Alasan metode acuan", alasan_acuan),
        ("Informasi koordinat", prep["info_koordinat"]),
        ("Versi Python", sys.version.split()[0]),
        ("Versi pandas / scikit-learn", f"{pd.__version__} / {sklearn.__version__}"),
    ]
    return pd.DataFrame(baris, columns=["Parameter", "Nilai"]).astype({"Nilai": str})


def _nama_sheet(teks):
    return re.sub(r"[\[\]:*?/\\]", "", str(teks))[:31]


def tabel_centroid(prep, label, k):
    """Centroid (rata-rata anggota) satuan asli dan terstandarisasi, lengkap dengan status."""
    status = nama_status(k)
    c_asli, c_std = hitung_centroid(prep["fitur"], prep["Z"], label, prep["nama_fitur"])
    for t in (c_asli, c_std):
        t.insert(1, "Status", [status[i] for i in t["Cluster"]])
    return c_asli, c_std


def buat_excel(data, prep, kl, acuan, banding, kol_wilayah=None, tambahan=None, alasan_acuan=""):
    """Berkas Excel lengkap untuk EPD. Mengembalikan bytes.

    banding  = tabel perbandingan K-Means dan Agglomerative.
    tambahan = {nama_sheet: DataFrame} untuk sheet ekstra (mis. tabel pemilihan K).
    """
    k_km, k_ag = kl["k_km"], kl["k_ag"]
    k = k_acuan(kl, acuan)
    hasil = susun_hasil(prep, kl, acuan)
    status = nama_status(k)
    label = label_acuan(kl, acuan)
    c_asli, c_std = tabel_centroid(prep, label, k)
    km_asli, km_std = tabel_centroid(prep, kl["km"], k_km)
    ag_asli, ag_std = tabel_centroid(prep, kl["agglo"], k_ag)
    sil = pd.concat([ringkasan_silhouette(nilai_silhouette(prep["X"], kl["km"]), kl["km"], nama_status(k_km))
                     .assign(Metode="K-Means"),
                     ringkasan_silhouette(nilai_silhouette(prep["X"], kl["agglo"]), kl["agglo"], nama_status(k_ag))
                     .assign(Metode="Agglomerative")])
    silang = tabel_silang(kl["km"], kl["agglo"]).reset_index().rename(columns={"K-Means": "Cluster K-Means"})
    silang.columns = [str(c) if i == 0 else f"Agglo {c}" for i, c in enumerate(silang.columns)]
    wilayah = ringkasan_wilayah(hasil, kol_wilayah, k)
    pola = istilah.pola_cluster(prep["baris"], label, k, status)

    lembar = {"HASIL_AKHIR": hasil,
              "ARTI_STATUS": istilah.tabel_status(hasil, c_std, k, status, prep["nama_fitur"]),
              "POLA_CLUSTER": pola,
              "PERBANDINGAN_METODE": banding.map(lambda v: round(v, 4) if isinstance(v, float) else v),
              "TABEL_SILANG": silang,
              "SILHOUETTE_PER_CLUSTER": sil,
              "CENTROID_KMEANS_ASLI": km_asli, "CENTROID_KMEANS_STANDAR": km_std,
              "PUSAT_AGGLO_ASLI": ag_asli, "PUSAT_AGGLO_STANDAR": ag_std,
              "PROFIL_KMEANS": profil_cluster(hasil, prep["nama_fitur"], k_km, "Cluster_KMeans"),
              "PROFIL_AGGLO": profil_cluster(hasil, prep["nama_fitur"], k_ag, "Cluster_Agglomerative")}
    if wilayah is not None:
        lembar["PER_WILAYAH"] = wilayah
    for i in range(1, k + 1):
        nama = _nama_sheet(f"Anggota_{i}_{status[i].replace(' ', '_')}")
        lembar[nama] = hasil[hasil[KOLOM_AKHIR] == i]
    for nama, tabel_x in (tambahan or {}).items():
        lembar[nama] = tabel_x
    lembar["PARAMETER"] = tabel_parameter(data, prep, kl, acuan, alasan_acuan)
    lembar["JEJAK_PERSIAPAN"] = prep["log"]
    if len(prep["dibuang"]):
        lembar["DATA_DIHAPUS"] = prep["dibuang"]
    lembar["KAMUS_KOLOM"] = kamus_kolom(hasil, prep["nama_fitur"])
    lembar["ARTI_ATRIBUT"] = istilah.tabel_atribut(prep["nama_fitur"])
    lembar["KAMUS_ISTILAH"] = istilah.tabel_glosarium()

    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as penulis:
        for nama, df in lembar.items():
            nama = _nama_sheet(nama)
            df.to_excel(penulis, sheet_name=nama, index=False)
            ws = penulis.sheets[nama]
            ws.freeze_panes = "A2"
            for kolom in ws.columns:
                panjang = max((len(str(c.value)) for c in kolom[:200] if c.value is not None), default=0)
                ws.column_dimensions[kolom[0].column_letter].width = min(max(panjang + 2, 10), 55)
            for sel in ws[1]:
                sel.font = Font(bold=True)
    return buf.getvalue()


def ke_csv(df):
    """CSV dengan penyandian UTF-8 BOM supaya terbuka benar di Excel."""
    return df.to_csv(index=False).encode("utf-8-sig")
