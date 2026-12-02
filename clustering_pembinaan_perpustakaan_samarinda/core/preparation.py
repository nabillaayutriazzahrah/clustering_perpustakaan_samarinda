"""Persiapan data. Data asli tidak pernah diubah (selalu bekerja pada salinan).

Aturan penanganan nilai kosong (tanpa median otomatis):
- atribut angka yang kosong di data asli -> baris dihapus (nilainya tidak diketahui);
- atribut kategori/biner/kode yang kosong di data asli -> diisi modus (nilai terbanyak).
Setiap baris yang dihapus dicatat jumlah dan alasannya.
"""
import hashlib

import numpy as np
import pandas as pd

from . import atribut as A

# Satu-satunya metode normalisasi, dipakai sama persis oleh K-Means dan Agglomerative.
NAMA_NORMALISASI = "Standardisasi Z-score (rata-rata 0, simpangan baku 1)"


def kolom_kosong(df):
    return [c for c in df.columns if df[c].isna().all()]


def kolom_numerik(df):
    """Kolom angka berisi data lembaga (bukan konstanta satu sel dan bukan kolom kosong)."""
    return [c for c in df.columns
            if pd.api.types.is_numeric_dtype(df[c]) and not pd.api.types.is_bool_dtype(df[c])
            and A.jenis(df, c) in (A.NUMERIK, A.BINER, A.KODE)]


def normalisasi_nama(seri):
    return seri.astype(str).str.strip().str.lower().str.replace(r"\s+", " ", regex=True)


def deteksi_koordinat(df):
    huruf = {c: str(c).lower() for c in df.columns}
    lat = [c for c, v in huruf.items() if v.startswith("lat")]
    lon = [c for c, v in huruf.items() if v.startswith(("lon", "lng"))]
    nama = [c for c, v in huruf.items() if "nama" in v]
    if lat and lon:
        return {"nama": nama[0] if nama else df.columns[0], "lat": lat[0], "lon": lon[0]}
    return None


def _asal(df, fitur):
    """Kolom data asli dari sebuah atribut (atribut itu sendiri jika bukan kolom turunan)."""
    return A.cari_kolom(df, A.ASAL.get(A.kunci(fitur), "")) or fitur


def rencana_penanganan(df, fitur):
    """Daftar nilai kosong pada atribut terpilih (dilihat dari data aslinya) dan cara menanganinya."""
    baris = []
    for f in fitur:
        asal = _asal(df, f)
        n = int(df[asal].isna().sum())
        if n == 0:
            continue
        if A.jenis(df, asal) == A.NUMERIK:
            cara = "Hapus baris"
            alasan = ("Atribut angka; nilainya tidak diketahui. Median tidak dipakai karena belum tentu "
                      "menggambarkan lembaga tersebut.")
            if asal != f and df.loc[df[asal].isna(), f].notna().any():
                alasan += f" (Di file ini, {f} untuk baris tersebut sudah terisi median; nilai itu tidak dipakai.)"
        else:
            modus = df[asal].dropna().astype(str).str.strip().mode().iloc[0]
            persen = (df[asal].astype(str).str.strip() == modus).sum() / df[asal].notna().sum() * 100
            cara = f"Isi modus: {modus}"
            alasan = f"Atribut kategori; modus = nilai terbanyak ({persen:.1f}% data terisi).".replace(".", ",", 1)
        baris.append({"Atribut": str(f), "Data asli": str(asal), "Kosong": n, "Penanganan": cara, "Alasan": alasan})
    return pd.DataFrame(baris, columns=["Atribut", "Data asli", "Kosong", "Penanganan", "Alasan"])


def _modus_teks(seri):
    """(daftar nilai modus, frekuensi modus, jumlah data terisi)."""
    isi = seri.dropna()
    if isi.empty:
        return [], 0, 0
    hitung = isi.value_counts()
    return list(hitung[hitung == hitung.max()].index), int(hitung.max()), len(isi)


def _p(x):
    return f"{x:.1f}".replace(".", ",")


def _fmt(v):
    return f"{v:g}" if isinstance(v, (int, float, np.integer, np.floating)) else str(v)


def dasar_penanganan(df, fitur):
    """Dasar penanganan nilai kosong per atribut asli: apakah modus layak dipakai, dan mengapa.

    Menghasilkan daftar kalimat (satu daftar per atribut asli yang punya sel kosong)."""
    hasil = []
    kol_jenjang = A.cari_kolom(df, "KATEGORI 1")
    kol_nama = A.cari_kolom(df, "NAMA LEMBAGA") or df.columns[0]
    for asal in dict.fromkeys(_asal(df, f) for f in fitur):
        kosong = df[asal].isna()
        n = int(kosong.sum())
        if n == 0:
            continue
        modus, frek, terisi = _modus_teks(df[asal] if A.jenis(df, asal) == A.NUMERIK
                                          else df[asal].astype("string").str.strip())
        persen = frek / max(terisi, 1) * 100
        nama = ", ".join(df.loc[kosong, kol_nama].astype(str))
        kal = [f"Sel kosong: {n} dari {len(df)} baris ({_p(n / len(df) * 100)}%), yaitu {nama}."]
        if A.jenis(df, asal) == A.NUMERIK:
            kal.append(f"Modus seluruh data = {', '.join(map(_fmt, modus))}, hanya muncul {frek} kali dari {terisi} "
                       f"data ({_p(persen)}%). Atribut ini berupa angka dengan banyak nilai berbeda "
                       f"({df[asal].nunique()} nilai), jadi nilai terbanyak tidak mewakili lembaga lain.")
            if kol_jenjang:
                for i in df.index[kosong]:
                    j = df.at[i, kol_jenjang]
                    m, f_, t_ = _modus_teks(df.loc[df[kol_jenjang] == j, asal])
                    if len(m) > 1:
                        kal.append(f"{df.at[i, kol_nama]} ({j}): di jenjang {j} tidak ada modus tunggal; "
                                   f"{len(m)} nilai berbeda ({', '.join(map(_fmt, m))}) sama-sama muncul {f_} kali "
                                   f"dari {t_} data.")
                    elif m:
                        kal.append(f"{df.at[i, kol_nama]} ({j}): modus jenjang {j} = {_fmt(m[0])}, muncul {f_} "
                                   f"kali dari {t_} data ({_p(f_ / max(t_, 1) * 100)}%).")
            kal.append("Median tidak dipakai karena hanya titik tengah data dan belum tentu menggambarkan lembaga "
                       "tersebut. Modus juga tidak memiliki dasar yang kuat, sehingga baris tersebut **dihapus**. "
                       f"Data yang berkurang hanya {n} baris ({_p(n / len(df) * 100)}%).")
        else:
            kal.append(f"Modus = '{modus[0]}', muncul {frek} kali dari {terisi} data terisi ({_p(persen)}%), jauh "
                       "lebih banyak dari nilai lain.")
            if "AKREDITASI" in A.kunci(asal):
                kal.append("Dasar tambahan: akreditasi perpustakaan dibuktikan dengan sertifikat, sehingga sel yang "
                           "kosong berarti tidak ada catatan akreditasi. Karena itu paling wajar dianggap 'Belum "
                           "Terakreditasi'. Asumsi ini sebaiknya dikonfirmasi ke Dinas.")
            kal.append("Karena itu sel kosong **diisi modus**, sehingga tidak ada baris yang hilang.")
        hasil.append((str(asal), kal))
    return hasil


# ------------------------------------------------------------------ atribut turunan dari data mentah
BATAS_PERSENTIL = 95
_KODE_AKREDITASI = {"A": 3, "B": 2, "C": 1, "BELUM TERAKREDITASI": 0}
_TANPA_KEPALA = {"belum diketahui", "tidak ada"}
_JENJANG_SEKOLAH = {"SD", "MI", "SMP", "MTS", "SMA", "SMK", "MA"}

# (atribut yang dibuat, dibuat dari kolom mentah, aturan) -> ditampilkan di Tahap 4
ATURAN_TRANSFORMASI = [
    ("GEDUNG_MILIK_NEGARA", "STATUS GEDUNG", "1 jika 'Bangunan Milik Negara', selain itu 0."),
    ("NILAI_AKREDITASI_SEKOLAH", "AKREDITASI SEKOLAH", "A = 3, B = 2, C = 1, Belum Terakreditasi = 0."),
    ("NILAI_AKREDITASI_PERPUS", "AKREDITASI PERPUSTAKAAN",
     "A = 3, B = 2, C = 1, Belum Terakreditasi = 0. Sel kosong tetap kosong di sini dan ditangani pada penanganan data kotor."),
    ("RUANGAN_DIBATASI", "JUMLAH RUANGAN", "Nilai di atas persentil 95 dibatasi sebesar batas tersebut."),
    ("LOG_RUANGAN", "JUMLAH RUANGAN", "LN(1 + RUANGAN_DIBATASI), meredam nilai yang sangat besar."),
    ("KUNJUNGAN_DIBATASI", "RATA-RATA KUNJUNGAN",
     "Nilai di atas persentil 95 dibatasi. Sel kosong tetap kosong (tidak diisi median)."),
    ("LOG_KUNJUNGAN", "RATA-RATA KUNJUNGAN", "LN(1 + KUNJUNGAN_DIBATASI)."),
    ("SEKOLAH_TERAKREDITASI", "AKREDITASI SEKOLAH", "1 jika NILAI_AKREDITASI_SEKOLAH lebih dari 0 (hanya keterangan)."),
    ("STATUS_NEGERI", "KATEGORI 2", "1 jika 'NEGERI', selain itu 0 (hanya keterangan)."),
    ("KEPALA_PERPUS_TERDATA", "KEPALA PERPUSTAKAAN",
     "0 jika 'Belum diketahui' atau 'Tidak ada', selain itu 1 (hanya keterangan, tidak dipakai)."),
    ("JENIS", "KATEGORI 1", "Sekolah (SD, MI, SMP, SMA, SMK) atau Non-sekolah (selain itu) (hanya keterangan)."),
]


def butuh_transformasi(df):
    """True jika data berisi kolom mentah tetapi belum berisi atribut turunan (file data mentah)."""
    return any(A.cari_kolom(df, a) is None and A.cari_kolom(df, m) is not None
               for a, m, _ in ATURAN_TRANSFORMASI)


def _kode_akreditasi(seri):
    teks = seri.astype("string").str.strip().str.upper()
    kode = teks.map(_KODE_AKREDITASI).astype("Float64")
    return kode.astype(float)           # kosong tetap NaN


def batas_persentil(seri):
    isi = pd.to_numeric(seri, errors="coerce").dropna()
    return float(np.percentile(isi, BATAS_PERSENTIL)) if len(isi) else float("nan")


def tambah_turunan(df):
    """Tambahkan atribut turunan dari kolom mentah. Hanya kolom yang belum ada yang dibuat.

    Data mentah tidak diubah dan sel kosong tidak diisi di sini; penanganannya ada di siapkan_data.
    Aturannya sama dengan rumus yang sebelumnya dihitung di Excel.
    """
    d = df.copy()

    def ada(nama):
        return A.cari_kolom(d, nama)

    def mentah(nama):
        return A.cari_kolom(d, nama)

    def baru(nama, nilai):
        if ada(nama) is None:
            d[nama] = nilai

    if mentah("STATUS GEDUNG"):
        baru("GEDUNG_MILIK_NEGARA",
             (d[mentah("STATUS GEDUNG")].astype("string").str.strip().str.lower() == "bangunan milik negara")
             .astype(int))
    if mentah("AKREDITASI SEKOLAH"):
        baru("NILAI_AKREDITASI_SEKOLAH", _kode_akreditasi(d[mentah("AKREDITASI SEKOLAH")]))
        if ada("NILAI_AKREDITASI_SEKOLAH") is not None:
            baru("SEKOLAH_TERAKREDITASI", (d[ada("NILAI_AKREDITASI_SEKOLAH")] > 0).astype(int))
    if mentah("AKREDITASI PERPUSTAKAAN"):
        baru("NILAI_AKREDITASI_PERPUS", _kode_akreditasi(d[mentah("AKREDITASI PERPUSTAKAAN")]))
    for kolom, dibatasi, log in (("JUMLAH RUANGAN", "RUANGAN_DIBATASI", "LOG_RUANGAN"),
                                 ("RATA-RATA KUNJUNGAN", "KUNJUNGAN_DIBATASI", "LOG_KUNJUNGAN")):
        k = mentah(kolom)
        if k:
            angka = pd.to_numeric(d[k], errors="coerce")
            baru(dibatasi, angka.clip(upper=batas_persentil(angka)))
            if ada(dibatasi) is not None:
                baru(log, np.log1p(d[ada(dibatasi)]))
    if mentah("KATEGORI 2"):
        baru("STATUS_NEGERI", (d[mentah("KATEGORI 2")].astype("string").str.strip().str.upper() == "NEGERI")
             .astype(int))
    if mentah("KEPALA PERPUSTAKAAN"):
        teks = d[mentah("KEPALA PERPUSTAKAAN")].astype("string").str.strip().str.lower()
        baru("KEPALA_PERPUS_TERDATA", (~teks.isin(_TANPA_KEPALA) & teks.notna()).astype(int))
    if mentah("KATEGORI 1"):
        baru("JENIS", np.where(d[mentah("KATEGORI 1")].astype("string").str.strip().str.upper()
                               .isin(_JENJANG_SEKOLAH), "Sekolah", "Non-sekolah"))
    return d


def tabel_transformasi(df):
    """Tabel ringkas atribut turunan yang dibuat di Tahap 4 (hanya yang benar-benar dibuat dari kolom mentah)."""
    baris = []
    for nama, asal, aturan in ATURAN_TRANSFORMASI:
        if A.cari_kolom(df, asal) is None:
            continue
        r = {"Atribut baru": nama, "Dibuat dari": asal, "Aturan": aturan}
        if nama.endswith("_DIBATASI"):
            r["Aturan"] += f" Batas = {batas_persentil(df[A.cari_kolom(df, asal)]):g}".replace(".", ",") + "."
        baris.append(r)
    return pd.DataFrame(baris, columns=["Atribut baru", "Dibuat dari", "Aturan"])


def sidik_data(X):
    """Sidik singkat data masukan, untuk memastikan kedua metode memakai data yang sama."""
    return hashlib.md5(np.ascontiguousarray(X, dtype=float).tobytes()).hexdigest()[:10]


def siapkan_data(df_raw, kol_nama, fitur, kol_info, koordinat=None):
    """Bangun data siap-cluster. df_raw TIDAK diubah."""
    log, dibuang = [], []
    df = df_raw.copy()
    df.insert(0, "ID_Baris_Asli", df.index + 2)   # nomor baris di Excel (baris 1 = judul kolom)
    log.append({"Langkah": "Data awal", "Baris": len(df), "Dihapus": 0, "Keterangan": "Salinan data asli"})

    def hapus(mask, alasan, langkah):
        nonlocal df
        if mask.any():
            dibuang.append(df[mask].assign(Alasan_Dihapus=alasan))
        df = df[~mask]
        log.append({"Langkah": langkah, "Baris": len(df), "Dihapus": int(mask.sum()), "Keterangan": alasan})

    kolom_asli = [c for c in df.columns if c != "ID_Baris_Asli"]
    hapus(df.duplicated(subset=kolom_asli).values, "Baris sama persis dengan baris lain", "Hapus duplikat")

    for f in fitur:
        asal = _asal(df_raw, f)
        kosong = df[asal].isna()
        if not kosong.any():
            continue
        if A.jenis(df_raw, asal) == A.NUMERIK:
            hapus(kosong.values, f"{asal} kosong di data asli (nilai tidak diketahui)", f"Nilai kosong {asal}")
        else:
            modus = df_raw.loc[df_raw[asal].notna(), f].mode().iloc[0]
            teks = df_raw[asal].dropna().astype(str).str.strip().mode().iloc[0]
            df.loc[kosong, f] = modus
            if asal != f:
                df.loc[kosong, asal] = teks      # kolom keterangan ikut terisi modus yang sama
            log.append({"Langkah": f"Nilai kosong {asal}", "Baris": len(df), "Dihapus": 0,
                        "Keterangan": f"{int(kosong.sum())} sel diisi modus '{teks}' ({f} = {modus:g})"})

    sisa = df[fitur].isna().any(axis=1)
    if sisa.any():
        hapus(sisa.values, "Atribut clustering kosong", "Nilai kosong lain")

    df = df.reset_index(drop=True)
    if len(df) < 10:
        raise ValueError("Data yang tersisa terlalu sedikit untuk clustering (kurang dari 10 baris).")
    f = df[fitur].astype(float)
    mean, std = f.mean(), f.std(ddof=0)
    nol = [str(c) for c in fitur if std[c] == 0]
    if nol:
        raise ValueError(f"Atribut berikut nilainya sama semua sehingga tidak bisa dipakai: {', '.join(nol)}")
    Z = ((f - mean) / std).to_numpy()
    X = Z   # data yang masuk ke K-Means dan Agglomerative: Z-score, tanpa pilihan lain
    log.append({"Langkah": "Normalisasi", "Baris": len(df), "Dihapus": 0, "Keterangan": NAMA_NORMALISASI})

    info = pd.DataFrame({"ID_Baris_Asli": df["ID_Baris_Asli"], "Nama": df[kol_nama].astype(str)})
    for c in kol_info:
        if c not in info.columns and c != kol_nama:
            info[c] = df[c].values

    info_koordinat = "Tidak ada koordinat"
    if koordinat is not None:
        k = koordinat["df"][[koordinat["nama"], koordinat["lat"], koordinat["lon"]]].copy()
        k.columns = ["_nama", "Latitude", "Longitude"]
        k["Latitude"] = A.bersihkan_koordinat(k["Latitude"])[0]
        k["Longitude"] = A.bersihkan_koordinat(k["Longitude"])[0]
        k["_kunci"] = normalisasi_nama(k["_nama"])
        k = k.drop_duplicates("_kunci").drop(columns="_nama")
        info["_kunci"] = normalisasi_nama(info["Nama"])
        info = info.merge(k, on="_kunci", how="left").drop(columns="_kunci")
        cocok = int((info["Latitude"].notna() & info["Longitude"].notna()).sum())
        info_koordinat = f"Koordinat lengkap untuk {cocok} dari {len(info)} data"

    dibuang = pd.concat(dibuang, ignore_index=True) if dibuang else pd.DataFrame()
    return {"info": info, "fitur": f, "X": X, "Z": Z, "mean": mean, "std": std,
            "normalisasi": NAMA_NORMALISASI,
            "log": pd.DataFrame(log), "dibuang": dibuang, "nama_fitur": list(fitur),
            "kol_nama": kol_nama, "info_koordinat": info_koordinat, "baris": df,
            "n_awal": len(df_raw), "sidik": sidik_data(X)}
