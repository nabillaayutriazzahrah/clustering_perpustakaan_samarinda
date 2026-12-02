"""Kamus atribut dan statistik sesuai jenis atribut.

Arti setiap kode diambil dari rumus di file Excel (sheet BERSIH_BARU), misalnya
NILAI_AKREDITASI_SEKOLAH = IF(A,3, IF(B,2, IF(C,1,0))). Jika file lain diunggah dan kolomnya
tidak dikenal, jenis atribut ditebak dari isinya.
"""
import numpy as np
import pandas as pd

# ------------------------------------------------------------------ jenis atribut
IDENTITAS = "Identitas"
KATEGORI = "Kategori (teks)"
TEKS = "Teks bebas"
BINER = "Biner (0/1)"
KODE = "Kode kategori"
NUMERIK = "Numerik"
KONSTANTA = "Konstanta"
KOSONG = "Kosong"

URUTAN_JENIS = [IDENTITAS, NUMERIK, BINER, KODE, KATEGORI, TEKS, KONSTANTA, KOSONG]

FITUR_BAWAAN = ["LOG_RUANGAN", "GEDUNG_MILIK_NEGARA", "NILAI_AKREDITASI_SEKOLAH",
                "NILAI_AKREDITASI_PERPUS", "LOG_KUNJUNGAN"]

# Tidak ditampilkan pada statistik dan tidak dipakai (arahan dosen).
TIDAK_DITAMPILKAN_DI_STATISTIK = {"KEPALA_PERPUS_TERDATA"}

KODE_AKREDITASI = {3: "A", 2: "B", 1: "C", 0: "Belum terakreditasi"}

# Nama kolom pada file versi lama (v2) -> nama pada file versi baru (v3).
ALIAS = {"KEPALA_BINER": "KEPALA_PERPUS_TERDATA", "GEDUNG_NEGARA_BINER": "GEDUNG_MILIK_NEGARA",
         "TERAKREDITASI_BINER": "SEKOLAH_TERAKREDITASI", "NEGERI_BINER": "STATUS_NEGERI",
         "AKREDITASI_SEKOLAH_NILAI": "NILAI_AKREDITASI_SEKOLAH", "AKR_PERPUS_FIX": "AKREDITASI_PERPUS_FINAL",
         "AKR_PERPUS_NILAI": "NILAI_AKREDITASI_PERPUS", "KUNJUNGAN_FIX": "KUNJUNGAN_DIBATASI",
         "LN_KUNJUNGAN": "LOG_KUNJUNGAN", "BATAS_ATAS": "BATAS_ATAS_KUNJUNGAN", "RUANGAN_FIX": "RUANGAN_DIBATASI",
         "LN_RUANGAN": "LOG_RUANGAN", "BATAS_RUANGAN": "BATAS_ATAS_RUANGAN"}

# Kolom asal (data asli) dari setiap kolom turunan. Dipakai untuk memeriksa nilai kosong di data asli.
ASAL = {"LOG_KUNJUNGAN": "RATA-RATA KUNJUNGAN", "KUNJUNGAN_DIBATASI": "RATA-RATA KUNJUNGAN",
        "LOG_RUANGAN": "JUMLAH RUANGAN", "RUANGAN_DIBATASI": "JUMLAH RUANGAN",
        "NILAI_AKREDITASI_PERPUS": "AKREDITASI PERPUSTAKAAN", "AKREDITASI_PERPUS_FINAL": "AKREDITASI PERPUSTAKAAN",
        "NILAI_AKREDITASI_SEKOLAH": "AKREDITASI SEKOLAH", "SEKOLAH_TERAKREDITASI": "AKREDITASI SEKOLAH",
        "GEDUNG_MILIK_NEGARA": "STATUS GEDUNG", "STATUS_NEGERI": "KATEGORI 2",
        "KEPALA_PERPUS_TERDATA": "KEPALA PERPUSTAKAAN"}

_KET_LEMBAGA = "Keterangan lembaga atau lokasi, bukan kondisi perpustakaan."

KAMUS = {
    "NAMA LEMBAGA": dict(nama="Nama lembaga", jenis=IDENTITAS, arti="Nama perpustakaan/lembaga binaan.",
                         alasan="Identitas. Hanya penanda baris, tidak ikut dihitung."),
    "KATEGORI 1": dict(nama="Jenjang lembaga", jenis=KATEGORI, arti="SD, MI, SMP, SMA, SMK, UMUM, KHUSUS, PT.",
                       alasan=_KET_LEMBAGA),
    "KATEGORI 2": dict(nama="Status lembaga", jenis=KATEGORI, arti="NEGERI, SWASTA, atau POJOK BACA.",
                       alasan=_KET_LEMBAGA),
    "KECAMATAN": dict(nama="Kecamatan", jenis=KATEGORI, arti="Wilayah kecamatan.", alasan=_KET_LEMBAGA),
    "KELURAHAN": dict(nama="Kelurahan", jenis=KATEGORI, arti="Wilayah kelurahan.", alasan=_KET_LEMBAGA),
    "JUMLAH RUANGAN": dict(nama="Jumlah ruangan (data asli)", jenis=NUMERIK, arti="Jumlah ruangan, data asli.",
                           alasan="Data asli dengan nilai ekstrem. Sudah diwakili LOG_RUANGAN.",
                           alasan_pakai="Kondisi sarana: daya tampung. Nilainya dibatasi dan diubah ke skala log di Tahap 4."),
    "STATUS GEDUNG": dict(nama="Status gedung", jenis=KATEGORI, arti="Milik negara, pribadi, atau bersama.",
                          alasan="Versi teks dari GEDUNG_MILIK_NEGARA.",
                          alasan_pakai="Kondisi sarana: kepastian gedung. Diubah menjadi 0/1 di Tahap 4."),
    "AKREDITASI SEKOLAH": dict(nama="Akreditasi sekolah", jenis=KATEGORI, arti="A, B, C, atau Belum Terakreditasi.",
                               alasan="Versi teks dari NILAI_AKREDITASI_SEKOLAH.",
                               alasan_pakai="Mutu lembaga induk. Diubah menjadi kode berurutan (A > B > C > belum) di Tahap 4."),
    "AKREDITASI PERPUSTAKAAN": dict(nama="Akreditasi perpustakaan (data asli)", jenis=KATEGORI,
                                    arti="A, B, C, atau Belum Terakreditasi. Ada sel kosong.",
                                    alasan="Versi teks dari NILAI_AKREDITASI_PERPUS.",
                                    alasan_pakai="Mutu perpustakaan. Sel kosong ditangani lebih dulu, lalu diubah menjadi kode berurutan di Tahap 4."),
    "KEPALA PERPUSTAKAAN": dict(nama="Kepala perpustakaan", jenis=TEKS, arti="Nama kepala perpustakaan.",
                                alasan="Nama orang, bukan ukuran kondisi."),
    "RATA-RATA KUNJUNGAN": dict(nama="Rata-rata kunjungan (data asli)", jenis=NUMERIK,
                                arti="Rata-rata kunjungan, data asli. Ada sel kosong.",
                                alasan="Data asli dengan sel kosong dan nilai ekstrem. Sudah diwakili LOG_KUNJUNGAN.",
                                alasan_pakai="Pemanfaatan perpustakaan. Nilainya dibatasi dan diubah ke skala log di Tahap 4."),
    "KEPALA_PERPUS_TERDATA": dict(
        nama="Kepala perpustakaan terdata", jenis=BINER, kode={1: "Tercatat", 0: "Belum diketahui"},
        arti="1 = nama kepala tercatat; 0 = 'Belum diketahui' atau 'Tidak ada'.",
        alasan="Nilai 0 berarti data kepala perpustakaan belum diketahui, jadi menggambarkan kelengkapan "
               "pencatatan, bukan kondisi perpustakaan."),
    "GEDUNG_MILIK_NEGARA": dict(
        nama="Gedung milik negara", jenis=BINER, kode={1: "Milik negara", 0: "Bukan milik negara"},
        arti="1 = Bangunan Milik Negara; 0 = milik pribadi atau bersama.",
        alasan_pakai="Kondisi sarana: kepastian gedung perpustakaan."),
    "SEKOLAH_TERAKREDITASI": dict(
        nama="Sekolah terakreditasi", jenis=BINER, kode={1: "Terakreditasi", 0: "Belum"},
        arti="1 = sekolah berakreditasi A/B/C; 0 = belum.",
        alasan="Turunan NILAI_AKREDITASI_SEKOLAH (bernilai 1 jika kodenya lebih dari 0). Jika dipakai bersama, "
               "akreditasi sekolah terhitung dua kali."),
    "STATUS_NEGERI": dict(
        nama="Lembaga negeri", jenis=BINER, kode={1: "Negeri", 0: "Swasta/pojok baca"},
        arti="1 = NEGERI; 0 = swasta atau pojok baca.",
        alasan="Status kelembagaan, bukan kondisi perpustakaan. Isinya hampir sama dengan GEDUNG_MILIK_NEGARA."),
    "NILAI_AKREDITASI_SEKOLAH": dict(
        nama="Akreditasi sekolah (kode)", jenis=KODE, kode=KODE_AKREDITASI,
        arti="Kode dari AKREDITASI SEKOLAH: A = 3, B = 2, C = 1, belum = 0.",
        alasan_pakai="Mutu lembaga induk. Kodenya berurutan (A > B > C > belum)."),
    "AKREDITASI_PERPUS_FINAL": dict(
        nama="Akreditasi perpustakaan (dilengkapi)", jenis=KATEGORI,
        arti="AKREDITASI PERPUSTAKAAN, sel kosong diisi 'Belum Terakreditasi'.",
        alasan="Versi teks dari NILAI_AKREDITASI_PERPUS."),
    "NILAI_AKREDITASI_PERPUS": dict(
        nama="Akreditasi perpustakaan (kode)", jenis=KODE, kode=KODE_AKREDITASI,
        arti="Kode dari AKREDITASI_PERPUS_FINAL: A = 3, B = 2, C = 1, belum = 0.",
        alasan_pakai="Mutu perpustakaan. Kodenya berurutan (A > B > C > belum)."),
    "KUNJUNGAN_DIBATASI": dict(
        nama="Rata-rata kunjungan (dibatasi)", jenis=NUMERIK,
        arti="Rata-rata kunjungan; nilai di atas persentil 95 dibatasi. Sel yang kosong di data asli terisi median "
             "oleh rumus Excel, tetapi aplikasi tidak memakai median: baris itu dihapus di Tahap 4.",
        alasan="Masih skala asli. Sudah diwakili LOG_KUNJUNGAN."),
    "LOG_KUNJUNGAN": dict(
        nama="Rata-rata kunjungan (skala log)", jenis=NUMERIK, arti="LN(1 + KUNJUNGAN_DIBATASI).",
        alasan_pakai="Pemanfaatan perpustakaan. Skala log meredam nilai yang sangat besar."),
    "BATAS_ATAS_KUNJUNGAN": dict(nama="Batas atas kunjungan", jenis=KONSTANTA, arti="Persentil 95 (satu sel).",
                                 alasan="Konstanta untuk rumus, bukan data lembaga."),
    "JENIS": dict(nama="Jenis lembaga", jenis=KATEGORI, arti="Sekolah atau Non-sekolah.", alasan=_KET_LEMBAGA),
    "RUANGAN_DIBATASI": dict(
        nama="Jumlah ruangan (dibatasi)", jenis=NUMERIK, arti="Jumlah ruangan; nilai di atas persentil 95 dibatasi.",
        alasan="Masih skala asli. Sudah diwakili LOG_RUANGAN."),
    "LOG_RUANGAN": dict(
        nama="Jumlah ruangan (skala log)", jenis=NUMERIK, arti="LN(1 + RUANGAN_DIBATASI).",
        alasan_pakai="Kondisi sarana: daya tampung. Skala log meredam nilai yang sangat besar."),
    "BATAS_ATAS_RUANGAN": dict(nama="Batas atas ruangan", jenis=KONSTANTA, arti="Persentil 95 (satu sel).",
                               alasan="Konstanta untuk rumus, bukan data lembaga."),
}


def kunci(kolom):
    k = str(kolom).strip().upper()
    return ALIAS.get(k, k)


def info(kolom):
    return KAMUS.get(kunci(kolom), {})


def nama_tampilan(kolom):
    return info(kolom).get("nama", str(kolom))


def arti_kode(kolom):
    return info(kolom).get("kode")


def kolom_mentah_fitur(df, fitur):
    """Atribut clustering -> kolom di df yang mewakilinya. Jika atributnya belum ada (data olahan yang belum
    dibersihkan), dipakai kolom asalnya."""
    hasil = []
    for f in fitur:
        c = cari_kolom(df, kunci(f))
        if c is None:
            c = cari_kolom(df, ASAL.get(kunci(f), ""))
        if c is not None and c not in hasil:
            hasil.append(c)
    return hasil


def cari_kolom(df, nama):
    """Kolom di df yang sesuai nama kamus (mendukung nama versi lama)."""
    return next((c for c in df.columns if kunci(c) == nama), None)


def jenis(df, kolom):
    s = df[kolom]
    if s.isna().all():
        return KOSONG
    if kunci(kolom) in KAMUS:
        return KAMUS[kunci(kolom)]["jenis"]
    isi = s.dropna()
    if pd.api.types.is_numeric_dtype(s) and not pd.api.types.is_bool_dtype(s):
        if len(isi) == 1:
            return KONSTANTA
        if set(pd.unique(isi)) <= {0, 1}:
            return BINER
        if "NILAI" in kunci(kolom) and isi.nunique() <= 10 and (isi % 1 == 0).all():
            return KODE
        return NUMERIK
    if "NAMA" in kunci(kolom) and isi.nunique() == len(isi):
        return IDENTITAS
    return KATEGORI if isi.nunique() <= 30 else TEKS


def kolom_per_jenis(df):
    hasil = {j: [] for j in URUTAN_JENIS}
    for c in df.columns:
        hasil[jenis(df, c)].append(c)
    return hasil


# ------------------------------------------------------------------ tab atribut
def huruf_kolom(i):
    """Indeks kolom (0, 1, ...) -> huruf kolom Excel (A, B, ..., Z, AA, ...)."""
    teks = ""
    i += 1
    while i:
        i, sisa = divmod(i - 1, 26)
        teks = chr(65 + sisa) + teks
    return teks


def tanpa_judul(kolom):
    return str(kolom).startswith("Unnamed")


def label_kolom(df, kolom):
    """Nama kolom untuk ditampilkan. Kolom tanpa judul di Excel ('Unnamed: 11') diberi keterangan hurufnya."""
    if tanpa_judul(kolom):
        return f"(kolom {huruf_kolom(list(df.columns).index(kolom))} tanpa judul)"
    return str(kolom)


def profil_atribut(df):
    baris = []
    for i, c in enumerate(df.columns, start=1):
        arti = info(c).get("arti")
        if arti is None and tanpa_judul(c):
            arti = "Kolom kosong tanpa judul di Excel (sisa format tabel), tidak berisi data."
        baris.append({"No": i, "Kolom Excel": huruf_kolom(i - 1), "Atribut": label_kolom(df, c),
                      "Jenis": jenis(df, c), "Terisi": int(df[c].notna().sum()), "Kosong": int(df[c].isna().sum()),
                      "Arti nilai": arti or "-"})
    return pd.DataFrame(baris)


# ------------------------------------------------------------------ statistik per jenis
def statistik_numerik(df, kolom):
    baris = []
    for c in kolom:
        s = pd.to_numeric(df[c], errors="coerce").dropna()
        baris.append({"Atribut": str(c), "Keterangan": nama_tampilan(c), "Terisi": len(s), "Rata-rata": s.mean(),
                      "Simpangan baku": s.std(),
                      "Minimum": s.min(), "Kuartil 1": s.quantile(.25), "Median": s.median(),
                      "Kuartil 3": s.quantile(.75), "Maksimum": s.max()})
    return pd.DataFrame(baris)


def statistik_biner(df, kolom):
    baris = []
    for c in kolom:
        s = df[c].dropna()
        n = max(len(s), 1)
        kode = arti_kode(c) or {1: "1", 0: "0"}
        n1, n0 = int((s == 1).sum()), int((s == 0).sum())
        banyak = 1 if n1 >= n0 else 0
        baris.append({"Atribut": str(c), "Nilai 1": f"{n1} ({n1 / n * 100:.1f}%)".replace(".", ","),
                      "Arti 1": kode[1], "Nilai 0": f"{n0} ({n0 / n * 100:.1f}%)".replace(".", ","),
                      "Arti 0": kode[0], "Paling banyak": f"{banyak} ({kode[banyak]})"})
    return pd.DataFrame(baris)


def statistik_kode(df, kolom):
    s = df[kolom].dropna()
    kode = arti_kode(kolom) or {v: str(v) for v in sorted(s.unique(), reverse=True)}
    hitung = s.value_counts()
    return pd.DataFrame([{"Kode": int(k), "Arti": a, "Jumlah": int(hitung.get(k, 0)),
                          "Persen": hitung.get(k, 0) / max(len(s), 1) * 100}
                         for k, a in sorted(kode.items(), reverse=True)])


def modus_kode(df, kolom):
    t = statistik_kode(df, kolom)
    return t.loc[t["Jumlah"].idxmax()]


# ------------------------------------------------------------------ data kotor
TANDA_TIDAK_VALID = {"?", "-", "--", "n/a", "na", "null", "nan", "#n/a"}


def jumlah_tidak_valid(df):
    """Sel berisi '?', '-', spasi saja, angka negatif, biner selain 0/1, atau kode di luar daftar."""
    per_jenis = kolom_per_jenis(df)
    n = 0
    for c in per_jenis[KATEGORI] + per_jenis[TEKS] + per_jenis[IDENTITAS]:
        isi = df[c].dropna().astype(str).str.strip()
        n += int(isi.str.lower().isin(TANDA_TIDAK_VALID).sum() + (isi == "").sum())
    for c in per_jenis[NUMERIK] + per_jenis[BINER] + per_jenis[KODE]:
        n += int((pd.to_numeric(df[c], errors="coerce") < 0).sum())
    for c in per_jenis[BINER]:
        n += int((~df[c].dropna().isin([0, 1])).sum())
    for c in per_jenis[KODE]:
        if arti_kode(c):
            n += int((~df[c].dropna().isin(list(arti_kode(c)))).sum())
    return n


def bersihkan_koordinat(s):
    """Teks koordinat -> angka. Penulisan tidak baku (koma desimal, spasi, titik di akhir) dirapikan;
    angkanya tidak diubah. Mengembalikan (angka, jumlah_sel_yang_dirapikan)."""
    langsung = pd.to_numeric(s, errors="coerce")
    teks = s.astype(str).str.strip().str.replace(" ", "", regex=False).str.replace(",", ".", regex=False)
    rapi = pd.to_numeric(teks.str.replace(r"\.+$", "", regex=True), errors="coerce")
    return rapi, int((langsung.isna() & rapi.notna() & s.notna()).sum())


def _batas(df, kol_batas, kol_data):
    b = cari_kolom(df, kol_batas)
    if b and df[b].notna().any():
        return float(df[b].dropna().iloc[0])
    isi = df[kol_data].dropna()
    return float(np.percentile(isi, 95)) if len(isi) else float("nan")


def data_mencurigakan(df):
    """Baris dengan nilai yang patut dicek. Tidak ada yang dihapus; hanya ditampilkan."""
    kolom_hasil = ["ID_Baris_Asli", "Nama", "Temuan", "Nilai"]
    if df.empty:  # data kosong: tidak ada yang bisa dicurigai
        return pd.DataFrame(columns=kolom_hasil)
    k, r = cari_kolom(df, "RATA-RATA KUNJUNGAN"), cari_kolom(df, "JUMLAH RUANGAN")
    nama = cari_kolom(df, "NAMA LEMBAGA") or df.columns[0]
    baris = []
    if k:
        batas = _batas(df, "BATAS_ATAS_KUNJUNGAN", k)
        for i in df.index[df[k] > batas]:
            baris.append((i, f"Kunjungan di atas persentil 95 ({batas:g})", f"{k} = {df.at[i, k]:g}"))
    if r:
        batas = _batas(df, "BATAS_ATAS_RUANGAN", r)
        for i in df.index[df[r] > batas]:
            baris.append((i, f"Ruangan di atas persentil 95 ({batas:g})".replace(".", ","), f"{r} = {df.at[i, r]:g}"))
    if k and r:
        for i in df.index[(df[r] == 0) & (df[k].fillna(0) == 0)]:
            baris.append((i, "Ruangan dan kunjungan sama-sama 0", f"{r} = 0, {k} = {df.at[i, k]:g}"
                          if pd.notna(df.at[i, k]) else f"{r} = 0, {k} kosong"))
    return pd.DataFrame([{"ID_Baris_Asli": int(i) + 2, "Nama": df.at[i, nama], "Temuan": t, "Nilai": v}
                         for i, t, v in baris], columns=["ID_Baris_Asli", "Nama", "Temuan", "Nilai"])


# ------------------------------------------------------------------ peran atribut dalam clustering
def korelasi(df, a, b):
    ka, kb = cari_kolom(df, a), cari_kolom(df, b)
    return float(df[ka].astype(float).corr(df[kb].astype(float))) if ka and kb else None


def alasan(df, kolom, fitur):
    d = info(kolom)
    if kolom in fitur:
        return d.get("alasan_pakai", "Dipilih sebagai atribut clustering.")
    teks = d.get("alasan")
    if kunci(kolom) == "STATUS_NEGERI":
        r = korelasi(df, "STATUS_NEGERI", "GEDUNG_MILIK_NEGARA")
        if r is not None:
            teks += f" (korelasi {r:.2f})".replace(".", ",")
    if teks:
        return teks
    j = jenis(df, kolom)
    if j == KOSONG:
        return "Kolom kosong seluruhnya."
    if j in (KATEGORI, TEKS):
        return "Teks; tidak dipakai menghitung jarak."
    return "Tidak dipilih untuk clustering."


GRUP_ALASAN = [
    ("Dipakai untuk clustering", "Menggambarkan kondisi perpustakaan, bisa dijadikan angka yang bersih, dan tidak "
                                 "mengulang atribut lain."),
    ("Identitas", "Hanya penanda baris (nama lembaga), tidak ikut dihitung."),
    ("Kolom kosong", "Tidak berisi data."),
    ("Konstanta rumus Excel", "Hanya satu sel berisi batas persentil 95 untuk rumus, bukan data lembaga."),
    ("Keterangan lembaga atau lokasi", "Menjelaskan jenis dan letak lembaga, bukan kondisi perpustakaan. Tetap "
                                       "ditampilkan di hasil akhir sebagai keterangan."),
    ("Nama orang atau kelengkapan catatan", "Nama kepala perpustakaan dan penanda apakah namanya tercatat. "
                                            "Nilai 0 berarti datanya belum diketahui, bukan kondisi perpustakaan."),
    ("Versi teks dari atribut yang sudah berupa kode", "Isinya sama dengan atribut kode/biner yang dipakai. "
                                                       "Teks tidak bisa dihitung jaraknya."),
    ("Data yang sama dalam skala lain", "Data asli dan versi 'dibatasi' dari ruangan dan kunjungan. Cukup satu "
                                        "versi yang dipakai, yaitu versi log."),
    ("Mengulang informasi atribut lain", "Turunan atau hampir sama dengan atribut yang dipakai, sehingga "
                                         "informasinya akan terhitung dua kali."),
    ("Lainnya", "Tidak dipilih untuk clustering."),
]

_GRUP_KAMUS = {
    "KATEGORI 1": 4, "KATEGORI 2": 4, "KECAMATAN": 4, "KELURAHAN": 4, "JENIS": 4,
    "KEPALA PERPUSTAKAAN": 5, "KEPALA_PERPUS_TERDATA": 5,
    "STATUS GEDUNG": 6, "AKREDITASI SEKOLAH": 6, "AKREDITASI PERPUSTAKAAN": 6, "AKREDITASI_PERPUS_FINAL": 6,
    "JUMLAH RUANGAN": 7, "RUANGAN_DIBATASI": 7, "RATA-RATA KUNJUNGAN": 7, "KUNJUNGAN_DIBATASI": 7,
    "LOG_RUANGAN": 7, "LOG_KUNJUNGAN": 7,
    "SEKOLAH_TERAKREDITASI": 8, "STATUS_NEGERI": 8, "GEDUNG_MILIK_NEGARA": 8,
    "NILAI_AKREDITASI_SEKOLAH": 8, "NILAI_AKREDITASI_PERPUS": 8,
}


def grup_atribut(df, kolom, fitur, kol_nama=None):
    """Nomor kelompok alasan (indeks GRUP_ALASAN) untuk satu kolom."""
    if kolom in fitur:
        return 0
    j = jenis(df, kolom)
    if kolom == kol_nama or j == IDENTITAS:
        return 1
    if j == KOSONG:
        return 2
    if j == KONSTANTA:
        return 3
    if kunci(kolom) in _GRUP_KAMUS:
        return _GRUP_KAMUS[kunci(kolom)]
    if j in (KATEGORI, TEKS):
        return 4
    return 9


def ringkasan_pemilihan(df, fitur, kol_nama=None):
    """Ringkasan alasan dari seluruh kolom menjadi atribut clustering, dikelompokkan per alasan."""
    kelompok = {}
    for c in df.columns:
        kelompok.setdefault(grup_atribut(df, c, fitur, kol_nama), []).append(label_kolom(df, c))
    baris = [{"Kelompok": GRUP_ALASAN[g][0], "Jumlah": len(kelompok[g]), "Atribut": ", ".join(kelompok[g]),
              "Alasan": GRUP_ALASAN[g][1]} for g in sorted(kelompok)]
    return pd.DataFrame(baris)


def peran_atribut(df, fitur, kol_nama=None):
    baris = []
    for c in df.columns:
        if c in fitur:
            peran, u = "Dipakai untuk clustering", 0
        elif c == kol_nama or jenis(df, c) == IDENTITAS:
            peran, u = "Identitas", 1
        else:
            peran, u = "Tidak dipakai", 2
        baris.append({"Atribut": label_kolom(df, c), "Peran": peran, "Alasan": alasan(df, c, fitur), "_u": u})
    return pd.DataFrame(baris).sort_values("_u", kind="stable").drop(columns="_u").reset_index(drop=True)


def peringatan_fitur(df, fitur):
    k = {kunci(c) for c in fitur}
    pesan = []
    if "KEPALA_PERPUS_TERDATA" in k:
        pesan.append("KEPALA_PERPUS_TERDATA sebaiknya tidak dipakai: nilai 0 berarti data kepala perpustakaan belum "
                     "diketahui, bukan kondisi perpustakaan.")
    if {"SEKOLAH_TERAKREDITASI", "NILAI_AKREDITASI_SEKOLAH"} <= k:
        pesan.append("SEKOLAH_TERAKREDITASI adalah turunan NILAI_AKREDITASI_SEKOLAH; akreditasi sekolah akan terhitung "
                     "dua kali.")
    if {"STATUS_NEGERI", "GEDUNG_MILIK_NEGARA"} <= k:
        pesan.append("STATUS_NEGERI dan GEDUNG_MILIK_NEGARA isinya hampir sama.")
    for dasar in (("JUMLAH RUANGAN", "RUANGAN_DIBATASI", "LOG_RUANGAN"),
                  ("RATA-RATA KUNJUNGAN", "KUNJUNGAN_DIBATASI", "LOG_KUNJUNGAN")):
        dipakai = [d for d in dasar if d in k]
        if len(dipakai) > 1:
            pesan.append(f"{', '.join(dipakai)} berasal dari data yang sama; cukup pakai salah satu.")
    return pesan


def koordinat_tidak_baku(koordinat):
    """Jumlah sel koordinat yang ditulis tidak baku (0 jika tidak ada sheet koordinat)."""
    if not koordinat:
        return 0
    return (bersihkan_koordinat(koordinat["df"][koordinat["lat"]])[1]
            + bersihkan_koordinat(koordinat["df"][koordinat["lon"]])[1])
