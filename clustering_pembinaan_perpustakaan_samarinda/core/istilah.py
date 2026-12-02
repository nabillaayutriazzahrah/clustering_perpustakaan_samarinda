"""Definisi istilah, arti status, dan kalimat penjelasan.

Tujuannya satu: setiap kata yang muncul di aplikasi/hasil (Baik, Sedang, Kurang,
Perlu Perhatian, cluster, centroid, dst.) harus punya arti dan dasar penentuan yang jelas
sehingga tidak membingungkan pembaca (dosen, Dinas, maupun tim EPD).
"""
import numpy as np
import pandas as pd

from . import atribut as A

AMBANG_CIRI = 0.5  # nilai terstandarisasi di atas +0,5 / di bawah -0,5 dianggap "menonjol"

ARTI_STATUS = {
    "Baik": "Kelompok dengan nilai rata-rata atribut paling tinggi.",
    "Sedang": "Urutan ketiga dari empat: di bawah Baik, di atas Kurang.",
    "Kurang": "Urutan kedua dari bawah: di atas Perlu Perhatian, di bawah Sedang.",
    "Perlu Perhatian": "Kelompok dengan nilai rata-rata atribut paling rendah.",
}

# Frasa penyebab (apa yang membuat sebuah kelompok berada di status itu) per atribut
FRASA = {
    "LOG_RUANGAN": ("ruangan sedikit", "ruangan banyak"),
    "GEDUNG_MILIK_NEGARA": ("sebagian besar bukan gedung milik negara", "sebagian besar gedung milik negara"),
    "NILAI_AKREDITASI_SEKOLAH": ("akreditasi sekolah rendah atau belum ada", "akreditasi sekolah tinggi"),
    "NILAI_AKREDITASI_PERPUS": ("akreditasi perpustakaan rendah atau belum ada", "perpustakaan sudah terakreditasi"),
    "LOG_KUNJUNGAN": ("rata-rata kunjungan sedikit", "rata-rata kunjungan banyak"),
}

# Saran tindakan Dinas untuk atribut yang rendah
AKSI = {
    "LOG_RUANGAN": "tinjau kecukupan ruang perpustakaan",
    "GEDUNG_MILIK_NEGARA": "cek status kepemilikan gedung",
    "NILAI_AKREDITASI_SEKOLAH": "dorong akreditasi sekolah",
    "NILAI_AKREDITASI_PERPUS": "dampingi akreditasi perpustakaan",
    "LOG_KUNJUNGAN": "adakan kegiatan literasi untuk menaikkan kunjungan",
}

# Tindakan dasar per status. Ini saran awal, bukan keputusan: perlu ditinjau Dinas.
TINDAKAN_DASAR = {
    "Baik": "Cukup dipantau berkala; tidak perlu pembinaan khusus.",
    "Sedang": "Pembinaan ringan: pengingat dan penguatan.",
    "Kurang": "Pembinaan terjadwal dan pendampingan.",
    "Perlu Perhatian": "Prioritas: kunjungi langsung untuk memastikan kondisi, lalu buat rencana pendampingan.",
}

CATATAN_RELATIF = (
    "**Status bersifat relatif:** membandingkan lembaga satu dengan yang lain, bukan standar resmi. "
    "Tidak semua lembaga bermasalah; yang berstatus Baik cukup dipantau. "
    "Saran adalah saran awal dan perlu dicek Dinas."
)

KET_CENTROID = ("Tanda **bintang** = centroid K-Means, yaitu titik pusat tiap cluster. Tanda **silang** pada "
                "Agglomerative = pusat yang dihitung dari rata-rata anggota (metode ini tidak punya centroid bawaan). "
                "Posisi diringkas ke 2 dimensi dengan PCA, jadi jarak di gambar hanya perkiraan.")

# Keterangan singkat tiap tahap: (intinya, langkah di aplikasi)
KET_RATA_BINER = ("Pada atribut biner (0/1), rata-rata anggota cluster dibaca sebagai proporsi lembaga bernilai 1 "
                  "(misalnya 0,80 = 80% lembaga di cluster itu bergedung milik negara), bukan rata-rata angka. Pada kode "
                  "akreditasi (0–3), rata-rata hanya dipakai untuk membandingkan posisi antar cluster; modus dan "
                  "persentasenya ada pada tabel pola kondisi di Tahap 6.")

PANDUAN = {
    1: ("Memahami masalah yang ingin dijawab dan tujuan clustering sebelum mengolah data.",
        "Baca latar belakang, tujuan, manfaat, dan dampak, lalu lanjut ke Data Acquisition."),
    2: ("Memuat satu file Excel berisi data asli dari perpustakaan dan data olahan (Data Cluster Pembinaan). "
        "File asli tidak diubah.",
        "Unggah file Excel, cek sheet data olahan dan sheet data asli, lalu klik Muat data ke aplikasi."),
    3: ("Mengenali isi data sesuai jenis atributnya, menemukan data kotor, menentukan atribut clustering, dan "
        "membandingkan data asli dengan data olahan.",
        "Buka kelima tab. Tab Data kotor berisi temuan dan alasan memilih 5 atribut; tab terakhir membandingkan "
        "data asli dan data olahan."),
    4: ("Membentuk atribut dari data olahan, menangani data kotor, lalu menyamakan skala dengan Z-score. Hasilnya dipakai "
        "bersama oleh kedua metode.",
        "Periksa tabel pembentukan atribut, tabel penanganan, dan alasan normalisasi, lalu klik Siapkan data."),
    "5A": ("Mengelompokkan data dengan K-Means. Jumlah cluster (K) dipilih dari Elbow, sebaran anggota, dan Silhouette.",
           "Baca urutan 8 langkah dari atas ke bawah. Hasil clustering baru muncul setelah tombol Jalankan K-Means ditekan."),
    "5B": ("Mengelompokkan data dengan Agglomerative pada data dan normalisasi yang sama dengan K-Means.",
           "Baca urutan 8 langkah dari atas ke bawah. Hasil clustering baru muncul setelah tombol Jalankan Agglomerative "
           "ditekan."),
    6: ("Membaca hasil: membandingkan K-Means dan Agglomerative, lalu menjelaskan ciri setiap cluster.",
        "Buka tab satu per satu. Berkas Excel dan CSV ada di tab Unduh."),
}

GLOSARIUM = [
    ("Cluster", "Kelompok lembaga yang kondisinya mirip. Nomor 1 = nilai atribut rata-rata terendah, "
                "makin besar makin tinggi."),
    ("Status (Baik, Sedang, Kurang, Perlu Perhatian)",
     "Nama untuk tiap cluster (bila K = 4), diurutkan dari rata-rata nilai atribut. Bersifat relatif."),
    ("Atribut", "Kolom yang dipakai untuk mengelompokkan, misalnya jumlah ruangan dan akreditasi."),
    ("Atribut biner", "Atribut yang hanya bernilai 0 atau 1, misalnya gedung milik negara (1) atau bukan (0)."),
    ("Kode kategori", "Kategori yang diubah menjadi angka, misalnya akreditasi A = 3, B = 2, C = 1, belum = 0."),
    ("Modus", "Nilai yang paling sering muncul. Dipakai untuk mengisi sel kosong pada atribut kategori."),
    ("Standardisasi (Z-score)", "Menyamakan skala atribut (rata-rata 0, simpangan baku 1) agar tidak ada atribut "
                                "yang mendominasi perhitungan jarak."),
    ("K-Means", "Metode yang mengelompokkan data berdasarkan jarak ke titik pusat (centroid) tiap cluster."),
    ("Agglomerative", "Metode yang menggabungkan data paling mirip secara bertahap sampai terbentuk K kelompok."),
    ("Centroid", "Titik pusat sebuah cluster K-Means, yaitu rata-rata nilai atribut seluruh anggotanya."),
    ("Silhouette", "Seberapa pas data berada di cluster-nya dibanding cluster terdekat lain. Skala -1 sampai 1, "
                   "makin besar makin baik. Nilai negatif berarti data lebih mirip cluster lain."),
    ("Silhouette plot", "Grafik nilai silhouette setiap anggota, dikelompokkan per cluster. Memperlihatkan ukuran "
                        "cluster dan anggota yang bernilai negatif, bukan hanya rata-ratanya."),
    ("Elbow", "Grafik inertia untuk beberapa K. Titik tempat penurunan mulai melandai (seperti siku) menjadi "
              "petunjuk kandidat K."),
    ("Inertia", "Jumlah jarak kuadrat tiap data ke pusat clusternya pada K-Means. Selalu turun jika K bertambah."),
    ("Kandidat K", "K di sekitar titik siku (satu di kiri dan satu di kanan) yang dibandingkan sebelum memilih."),
    ("Sebaran anggota", "Jumlah dan persentase anggota tiap cluster. Sebaran dianggap timpang bila ada cluster di bawah 5% "
                         "(terlalu kecil) atau di atas 40% data (terlalu dominan)."),
    ("Dendrogram", "Diagram pohon urutan penggabungan data pada Agglomerative. Makin tinggi garis penggabungan, "
                   "makin berbeda dua kelompok yang digabung."),
    ("Linkage", "Cara menghitung jarak antar kelompok saat digabung. Ward dipilih secara bawaan."),
    ("PCA", "Cara meringkas beberapa atribut menjadi 2 sumbu agar sebaran data bisa digambar."),
    ("Adjusted Rand Index", "Kemiripan dua hasil pengelompokan (1 = identik, 0 = seperti acak)."),
    ("ID_Baris_Asli", "Nomor baris pada file Excel sumber, untuk menelusuri data ke aslinya."),
]


def nama_atribut(kolom):
    return A.nama_tampilan(kolom)


def _frasa(kolom, rendah):
    pasangan = FRASA.get(A.kunci(kolom))
    if pasangan:
        return pasangan[0] if rendah else pasangan[1]
    return f"{nama_atribut(kolom).lower()} {'rendah' if rendah else 'tinggi'}"


def _aksi(kolom):
    return AKSI.get(A.kunci(kolom), f"tinjau {nama_atribut(kolom).lower()}")


def arti(status_nama, k, nomor):
    if status_nama in ARTI_STATUS:
        return ARTI_STATUS[status_nama]
    return f"Cluster {nomor} dari {k}, diurutkan dari nilai rata-rata terendah (1) sampai tertinggi ({k})."


def acuan_penamaan(nama_fitur, k):
    dasar = (f"Urutan status berasal dari rata-rata nilai terstandarisasi {len(nama_fitur)} atribut (bobot sama): "
             "makin tinggi makin baik. ")
    if k == 4:
        return dasar + "Terendah = Perlu Perhatian, tertinggi = Baik."
    return dasar + "Karena K bukan 4, cluster hanya diberi nomor (1 = terendah)."


def catatan_skala(nama_fitur):
    bagian = []
    kunci = {A.kunci(c) for c in nama_fitur}
    if {"NILAI_AKREDITASI_SEKOLAH", "NILAI_AKREDITASI_PERPUS"} & kunci:
        bagian.append("akreditasi A = 3, B = 2, C = 1, belum terakreditasi = 0")
    if "GEDUNG_MILIK_NEGARA" in kunci:
        bagian.append("gedung milik negara = 1, bukan = 0")
    return ("Skala nilai: " + "; ".join(bagian) + ".") if bagian else ""


def analisis_status(c_std, nama_fitur, k, status):
    """Untuk tiap cluster: (penyebab, tindakan Dinas), dihitung dari centroid terstandarisasi.

    Atribut dianggap menonjol bila nilainya di atas +0,5 atau di bawah -0,5 dari rata-rata seluruh data.
    """
    hasil = {}
    for i in range(1, k + 1):
        baris = c_std[c_std["Cluster"] == i]
        if baris.empty:
            hasil[i] = ("-", "-")
            continue
        z = {c: float(baris.iloc[0][c]) for c in nama_fitur}
        bawah = sorted([c for c in nama_fitur if z[c] <= -AMBANG_CIRI], key=lambda c: z[c])
        atas = sorted([c for c in nama_fitur if z[c] >= AMBANG_CIRI], key=lambda c: -z[c])
        frasa = [_frasa(c, True) for c in bawah] + [_frasa(c, False) for c in atas]
        penyebab = (("Dibanding rata-rata seluruh lembaga: " + ", ".join(frasa) + ".") if frasa
                    else "Nilainya mendekati rata-rata pada semua atribut.")
        tindakan = TINDAKAN_DASAR.get(status[i], "Tentukan tindak lanjut sesuai atribut yang rendah.")
        if bawah and status[i] != "Baik":
            tindakan += " Fokus: " + "; ".join(_aksi(c) for c in bawah) + "."
        hasil[i] = (penyebab, tindakan)
    return hasil


def _persen(x):
    return f"{x:.1f}".replace(".", ",")


def tabel_status(hasil, c_std, k, status, nama_fitur, kolom="Cluster_Akhir"):
    """Tabel arti status: arti, penyebab, tindakan Dinas, jumlah, persen. Dipakai di layar dan Excel."""
    jumlah = hasil[kolom].value_counts()
    total = len(hasil)
    analisis = analisis_status(c_std, nama_fitur, k, status)
    baris = []
    for i in range(1, k + 1):
        n = int(jumlah.get(i, 0))
        baris.append({"Nomor_Cluster": i, "Status": status[i], "Arti": arti(status[i], k, i),
                      "Penyebab": analisis[i][0], "Tindakan_Dinas": analisis[i][1],
                      "Jumlah_Lembaga": n, "Persen": round(n / total * 100, 1)})
    return pd.DataFrame(baris)


def tabel_atribut(nama_fitur):
    return pd.DataFrame({
        "Atribut": list(nama_fitur),
        "Nama_Tampilan": [nama_atribut(c) for c in nama_fitur],
        "Cara_Membaca_Nilai": [A.info(c).get("arti", "Lihat sumber data.") for c in nama_fitur],
    })


def tabel_glosarium():
    return pd.DataFrame(GLOSARIUM, columns=["Istilah", "Arti"])


def ringkasan_kalimat(hasil, k, status, kolom="Cluster_Akhir", awalan=""):
    """Kalimat ringkas hasil: menunjukkan sebaran apa adanya (tidak semua lembaga disamakan)."""
    total = len(hasil)
    jumlah = hasil[kolom].value_counts()
    bagian = [f"{status[i]} {int(jumlah.get(i, 0))} ({_persen(jumlah.get(i, 0) / total * 100)}%)"
              for i in range(k, 0, -1)]
    kalimat = f"**{awalan}Dari {total:,} lembaga:** ".replace(",", ".") + ", ".join(bagian) + "."
    if k == 4:
        kalimat += (f" Lembaga berstatus Baik ({int(jumlah.get(4, 0))}) cukup dipantau; "
                    "tindak lanjut difokuskan pada status Kurang dan Perlu Perhatian.")
    return kalimat


def angka(x, n=3):
    """Angka dengan koma desimal (gaya Indonesia) untuk kalimat penjelasan."""
    return f"{x:.{n}f}".replace(".", ",")


def tafsir_silhouette(nilai):
    """Pedoman umum membaca Silhouette (bukan aturan mutlak)."""
    if nilai > 0.5:
        return "terpisah jelas"
    if nilai >= 0.25:
        return "terpisah lemah"
    return "hampir tidak terpisah"


def alasan_pemilihan_k(tabel, rek, k_pilih, nama_acuan):
    """Alasan singkat pemilihan K dari angka yang benar-benar dihitung. Rinciannya ada pada tabel keputusan."""
    from .clustering import BATAS_DOMINAN, BATAS_KECIL, k_diperiksa, k_terbaik_lolos
    d = tabel.dropna(subset=["Silhouette"]).set_index("K")
    kand = rek["kandidat"]
    rec = rek["rekomendasi"]
    r = lambda k: rek["terbesar"][k][1]  # noqa: E731
    kal = [f"{nama_acuan} menunjuk K = {rek['acuan']}, sehingga kandidatnya K = " + ", ".join(map(str, kand)) + "."]
    gugur = [k for k in kand if k not in rek["lolos"]]
    timpang = [k for k in rek["lolos"] if k not in rek["seimbang"]]
    if gugur:
        kal.append("K = " + ", ".join(map(str, gugur)) + f" gugur: ada cluster di bawah {BATAS_KECIL:.0f}% data.")
    if timpang:
        kal.append("K = " + ", ".join(f"{k} (terbesar {_persen(r(k))}%)" for k in timpang)
                   + f" timpang: ada cluster di atas {BATAS_DOMINAN:.0f}% data.")
    if rek["masih_timpang"]:
        kal.append(f"Tidak ada kandidat yang memenuhi syarat sebaran, sehingga dipilih Silhouette tertinggi dari sisanya: "
                   f"**K = {rec}**. Cluster terbesarnya {_persen(r(rec))}% data; ini dicatat sebagai keterbatasan.")
    else:
        kal.append(f"Rekomendasi: **K = {rec}** (Silhouette {angka(d.loc[rec, 'Silhouette'])}, "
                   f"{int(d.loc[rec, 'Silhouette negatif'])} anggota negatif, cluster terbesar {_persen(r(rec))}%, "
                   f"terkecil {_persen(rek['terkecil'][rec][1])}%).")
    tertinggi = max(kand, key=lambda k: d.loc[k, "Silhouette"])
    if tertinggi != rec:
        kal.append(f"Silhouette K = {tertinggi} ({angka(d.loc[tertinggi, 'Silhouette'])}) lebih tinggi daripada "
                   f"K = {rec} ({angka(d.loc[rec, 'Silhouette'])}), tetapi tidak dipilih karena "
                   + ("ada cluster di bawah 5% data." if tertinggi in gugur else
                      f"sebarannya timpang (cluster terbesar {_persen(r(tertinggi))}%)."))
    _, terbaik = k_diperiksa(tabel, rek)
    if terbaik not in kand:
        kal.append(f"Silhouette tertinggi seluruh rentang ada pada K = {terbaik} ({angka(d.loc[terbaik, 'Silhouette'])}), "
                   f"tetapi cluster terkecilnya hanya {int(d.loc[terbaik, 'Anggota terkecil'])} anggota "
                   f"({_persen(d.loc[terbaik, 'Persen terkecil'])}%). Silhouette cenderung naik bila data dipecah menjadi "
                   "banyak kelompok kecil.")
    daftar, terbaik_lolos = k_terbaik_lolos(tabel)
    if terbaik_lolos is not None and terbaik_lolos != rec:
        kal.append(f"Catatan: di seluruh rentang K, K = {terbaik_lolos} juga memenuhi kedua syarat dengan Silhouette "
                   f"{angka(d.loc[terbaik_lolos, 'Silhouette'])}, tetapi berada di luar kandidat Elbow/lonjakan "
                   f"(acuan K = {rek['acuan']}) sehingga tidak dipilih di sini.")
    elif terbaik_lolos is None:
        kal.append("Catatan: tidak ada K pada seluruh rentang yang memenuhi kedua syarat sekaligus.")
    if k_pilih != rec and k_pilih in d.index:
        kal.append(f"K yang Anda pilih sendiri ({k_pilih}) berbeda dari rekomendasi (Silhouette "
                   f"{angka(d.loc[k_pilih, 'Silhouette'])}). Alasan memilihnya perlu dicatat dalam laporan.")
    return kal


def penilaian_k(tabel, rek, k):
    """Satu kalimat penilaian sebaran untuk satu K (dipakai pada pemeriksaan kandidat)."""
    from .clustering import BATAS_DOMINAN, BATAS_KECIL
    d = tabel.dropna(subset=["Silhouette"]).set_index("K").loc[k]
    masalah = []
    if d["Persen terkecil"] < BATAS_KECIL:
        masalah.append(f"cluster terkecil hanya {int(d['Anggota terkecil'])} anggota ({_persen(d['Persen terkecil'])}%"
                       f", di bawah batas {BATAS_KECIL:.0f}%)")
    if d["Persen terbesar"] > BATAS_DOMINAN:
        masalah.append(f"satu cluster memuat {int(d['Anggota terbesar'])} anggota ({_persen(d['Persen terbesar'])}%, "
                       f"di atas batas {BATAS_DOMINAN:.0f}%)")
    awal = f"K = {k}: Silhouette rata-rata {angka(d['Silhouette'])}, {int(d['Silhouette negatif'])} anggota negatif. "
    if masalah:
        return awal + "Sebarannya timpang karena " + " dan ".join(masalah) + ".", False
    return awal + (f"Sebaran wajar (terkecil {_persen(d['Persen terkecil'])}%, terbesar "
                   f"{_persen(d['Persen terbesar'])}%)."), True


# ------------------------------------------------------------------ pola kondisi tiap cluster (satuan asli)
def _kol(df, nama):
    return next((c for c in df.columns if A.kunci(c) == nama), None)


def pola_cluster(baris, label, k, status):
    """Pola kondisi tiap cluster dalam satuan asli, memakai kolom sumber bila tersedia."""
    df = baris.reset_index(drop=True).copy()
    df["_c"] = np.asarray(label)
    kol = {n: _kol(df, n) for n in ["RUANGAN_DIBATASI", "KUNJUNGAN_DIBATASI", "GEDUNG_MILIK_NEGARA", "NILAI_AKREDITASI_SEKOLAH",
                                    "NILAI_AKREDITASI_PERPUS", "JENIS", "KATEGORI 2"]}
    hasil = []
    for i in range(1, k + 1):
        g = df[df["_c"] == i]
        r = {"Cluster": i, "Status": status[i], "Jumlah anggota": len(g), "Persen": len(g) / len(df) * 100}
        if kol["RUANGAN_DIBATASI"]:
            r["Median ruangan"] = float(g[kol["RUANGAN_DIBATASI"]].median())
        if kol["KUNJUNGAN_DIBATASI"]:
            r["Median kunjungan"] = float(g[kol["KUNJUNGAN_DIBATASI"]].median())
        if kol["GEDUNG_MILIK_NEGARA"]:
            r["Gedung negara"] = float(g[kol["GEDUNG_MILIK_NEGARA"]].mean() * 100)
        if kol["NILAI_AKREDITASI_SEKOLAH"]:
            m = g[kol["NILAI_AKREDITASI_SEKOLAH"]].mode()
            r["Akreditasi sekolah (modus)"] = A.KODE_AKREDITASI.get(int(m.iloc[0]), "-") if len(m) else "-"
        if kol["NILAI_AKREDITASI_PERPUS"]:
            r["Perpustakaan terakreditasi"] = float((g[kol["NILAI_AKREDITASI_PERPUS"]] > 0).mean() * 100)
        if kol["JENIS"]:
            r["Non-sekolah"] = int((g[kol["JENIS"]].astype(str) == "Non-sekolah").sum())
        if kol["KATEGORI 2"]:
            vc = g[kol["KATEGORI 2"]].value_counts()
            r["Komposisi"] = ", ".join(f"{a.title()} {b}" for a, b in vc.items())
        hasil.append(r)
    return pd.DataFrame(hasil)


def kalimat_pola(p):
    """Satu kalimat per cluster dari tabel pola_cluster."""
    kalimat = []
    for _, r in p.iterrows():
        bagian = []
        if "Median ruangan" in r:
            bagian.append(f"median {angka(r['Median ruangan'], 0)} ruangan")
        if "Median kunjungan" in r:
            bagian.append(f"median rata-rata kunjungan {angka(r['Median kunjungan'], 0)}")
        if "Gedung negara" in r:
            bagian.append(f"{angka(r['Gedung negara'], 0)}% bergedung milik negara")
        if "Akreditasi sekolah (modus)" in r:
            bagian.append(f"akreditasi sekolah terbanyak {r['Akreditasi sekolah (modus)']}")
        if "Perpustakaan terakreditasi" in r:
            bagian.append(f"{angka(r['Perpustakaan terakreditasi'], 0)}% perpustakaannya terakreditasi")
        teks = (f"**Cluster {r['Cluster']} ({r['Status']})**, {r['Jumlah anggota']} lembaga "
                f"({_persen(r['Persen'])}%): " + ", ".join(bagian) + ".")
        if "Komposisi" in r:
            teks += f" Terdiri dari: {r['Komposisi']}."
        kalimat.append(teks)
    return kalimat
