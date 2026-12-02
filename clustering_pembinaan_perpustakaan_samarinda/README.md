# Aplikasi Clustering Perpustakaan Binaan Kota Samarinda

Aplikasi Streamlit untuk mengelompokkan perpustakaan binaan dengan **K-Means** dan **Agglomerative Clustering**
mengikuti 6 tahap CRISP-DM, lalu membandingkan kedua metode dan menjelaskan ciri setiap cluster.
Hasil dapat diunduh dalam **Excel** dan **CSV**.

## Cara menjalankan di VS Code

1. Ekstrak zip, lalu buka folder proyek di VS Code (File > Open Folder).
2. Buka terminal (Terminal > New Terminal) dan buat lingkungan virtual:
   ```
   python -m venv .venv
   ```
   - Windows: `.venv\Scripts\activate`
   - macOS/Linux: `source .venv/bin/activate`
3. Pasang library:
   ```
   pip install -r requirements.txt
   ```
4. Jalankan aplikasi:
   ```
   streamlit run app.py
   ```
   Browser terbuka otomatis (biasanya http://localhost:8501). Alternatif: tekan F5 di VS Code
   (konfigurasi ada di `.vscode/launch.json`).

Python yang disarankan: 3.10 atau lebih baru.

## Struktur folder

```
├── app.py                  # pintu masuk aplikasi + sidebar navigasi
├── requirements.txt
├── .streamlit/config.toml  # tema
├── data/
│   └── data_cleaning_v3_coba_coba.xlsx   # data sumber (dibaca saja, tidak pernah diubah)
├── core/                   # logika pengolahan
│   ├── atribut.py          # kamus atribut, statistik per jenis, data kotor
│   ├── preparation.py      # penanganan data kotor, normalisasi, koordinat
│   ├── clustering.py       # K-Means, Agglomerative, Elbow, Silhouette, kandidat K, perbandingan metode
│   ├── hasil.py            # tabel hasil akhir + Excel/CSV
│   ├── istilah.py          # arti status, alasan pemilihan K, pola cluster
│   ├── penjelasan.py       # teks penjelasan metode dan alur evaluasi (selalu tampil)
│   └── ui.py               # tabel, grafik, navigasi
└── tahap/                  # satu file per halaman
    ├── t1_bisnis.py        # 1. Business Understanding
    ├── t2_akuisisi.py      # 2. Data Acquisition
    ├── t3_pemahaman.py     # 3. Data Understanding
    ├── t4_persiapan.py     # 4. Data Preparation
    ├── t5a_kmeans.py       # 5. Data Clustering, submenu A. K-Means (halaman tersendiri)
    ├── t5b_agglomerative.py# 5. Data Clustering, submenu B. Agglomerative (halaman tersendiri)
    ├── t5_bersama.py       # bagian yang dipakai bersama 5A dan 5B (tabel parameter, sebaran, Silhouette, hasil)
    └── t6_interpretasi.py  # 6. Interpretation of Results
```

## Alur tahapan

| Tahap | Isi |
|---|---|
| 1. Business Understanding | Latar belakang, tujuan, manfaat, dampak, batasan |
| 2. Data Acquisition | Unggah **satu file Excel** (`data/Data_Cluster_Pembinaan.xlsx`) berisi tiga sheet: **Cluster_Pembinaan** (data olahan, 257 baris, 11 kolom A–K, dipakai untuk clustering), **DABASE** (data asli dari perpustakaan, 264 baris, 77 kolom, hanya pembanding), dan **Latitude & Longitude** (koordinat) |
| 3. Data Understanding | Lima tab: **Atribut dan tipe data**, **Statistik deskriptif** (numerik, biner, kode akreditasi dipisah), **Visualisasi (EDA)** sesuai jenis atribut, **Data kotor** (kosong, duplikat, nilai tidak valid, data mencurigakan, alasan 5 atribut), dan **Data asli vs olahan** (pencocokan lembaga dan daftar nilai yang diperbaiki) |
| 4. Data Preparation | **Pembentukan atribut dari data mentah** (pembatasan persentil 95, skala log, kode akreditasi, 0/1), satu tabel penanganan data kotor (tanpa median), normalisasi **Z-score satu-satunya** (tanpa pilihan lain) yang sama untuk kedua metode |
| 5. Data Clustering | Dua submenu terpisah di sidebar: **A. K-Means** dan **B. Agglomerative**. Setiap halaman: penjelasan metode dan alur evaluasi (langsung tampil) → tombol **Jalankan** → Elbow/dendrogram, kandidat K, sebaran anggota, Silhouette Plot dan Score, penentuan K, lalu hasil clustering. Hasil tersimpan saat rerun |
| 6. Interpretation of Results | Perbandingan K-Means vs Agglomerative, interpretasi tiap metode, karakteristik dan anggota, visualisasi, kesimpulan, unduhan |

## Keputusan metodologi utama

- **Statistik deskriptif sesuai jenis atribut.** Rata-rata/simpangan baku/kuartil hanya untuk atribut kuantitatif
  (JUMLAH RUANGAN, RATA-RATA KUNJUNGAN, KUNJUNGAN_DIBATASI, RUANGAN_DIBATASI, LOG_RUANGAN, LOG_KUNJUNGAN). Atribut biner dan kode
  akreditasi memakai jumlah, persentase, dan nilai terbanyak. KEPALA_PERPUS_TERDATA tidak ditampilkan dan tidak dipakai.
- **Dua data dalam satu file.** Data asli (DABASE) hanya dibandingkan dengan data olahan di Tahap 3 (`core/perbandingan.py`); data olahan yang dibersihkan di Tahap 4 dan dikelompokkan. Atribut turunan (LOG_RUANGAN, LOG_KUNJUNGAN, NILAI_AKREDITASI_*,
  GEDUNG_MILIK_NEGARA, dst.) dibentuk di Tahap 4 (`core/preparation.py`, fungsi `tambah_turunan`) dengan aturan yang sama
  seperti rumus Excel sebelumnya; hasilnya sudah diuji identik. File lama yang sudah berisi kolom turunan tetap bisa
  dibaca (kolom yang sudah ada tidak dibuat ulang), tetapi aplikasi menyarankan memakai data mentah.
- **Arti kode**: akreditasi A = 3, B = 2, C = 1, belum = 0.
- **Atribut kunjungan**: RATA-RATA KUNJUNGAN = data asli; KUNJUNGAN_DIBATASI = rata-rata kunjungan yang sudah
  dibersihkan (bukan jumlah total); LOG_KUNJUNGAN = versi logaritma yang dipakai clustering.
- **Data Preparation**: atribut angka yang kosong di data asli → baris dihapus (2 baris kunjungan kosong);
  atribut kategori yang kosong → diisi modus (10 akreditasi perpustakaan → "Belum Terakreditasi"). Median tidak
  dipakai. Data mencurigakan dipertahankan karena nilainya dibatasi di persentil 95 (Tahap 4). Hasil: **255 baris**.
- **Normalisasi**: hanya Z-score. K-Means dan Agglomerative (Ward) memakai jarak Euclidean, sehingga atribut berskala
  besar akan mendominasi jarak bila tidak distandarkan.
- **Pemilihan K (per metode, K boleh berbeda)**: kandidat = titik siku Elbow (K-Means) atau lonjakan jarak penggabungan
  (Agglomerative) serta satu K di kiri dan kanannya. Aturan: (1) K dengan cluster < 5% data gugur; (2) dari sisanya
  diutamakan K yang cluster terbesarnya ≤ 40% data; (3) dari yang memenuhi dipilih Silhouette tertinggi. Batas 5% dan
  40% adalah patokan kerja, bukan angka baku; ubah `BATAS_KECIL` dan `BATAS_DOMINAN` di `core/clustering.py` bila dosen
  menetapkan patokan lain. Dengan data ini: **K-Means K = 5**, **Agglomerative K = 4** (K = 5 pada Agglomerative
  memunculkan cluster 9 anggota dan cluster terbesar tetap 48,2%).
- **Ensemble dihapus.** Kedua metode dibandingkan pada data, atribut, dan normalisasi yang sama. Metode acuan status dipilih
  dengan aturan tertulis (syarat sebaran dulu; jika sama dan K sama: Silhouette, lalu anggota negatif; jika K berbeda:
  K-Means). Pengguna dapat memilih metode lain.
- **Status bernama** (Baik/Sedang/Kurang/Perlu Perhatian) hanya didefinisikan untuk K = 4. Untuk K lain cluster diberi
  nomor ("Cluster 1" = nilai atribut terendah).

## Hasil dengan pengaturan bawaan

| | K-Means (K = 5) | Agglomerative (ward, K = 4) |
|---|---|---|
| Silhouette | 0,309 | 0,340 |
| Anggota silhouette negatif | 2 | 13 |
| Jumlah anggota cluster 1 sampai K | 13, 57, 69, 81, 35 | 33, 58, 123, 41 |
| Cluster terkecil / terbesar | 5,1% / 31,8% | 12,9% / 48,2% |

Karena K berbeda, perbandingan memakai ARI (0,549), bukan persen nomor cluster yang sama. Metode acuan bawaan: K-Means.
Angka ini berasal dari perhitungan aplikasi pada dataset yang ada dan dapat dicek ulang di halaman 5A dan 5B.

## Berkas unduhan (tab Unduh pada Tahap 6)

- **Excel:** `HASIL_AKHIR` (pakai kolom `Cluster_Akhir` dan `Status`), `ARTI_STATUS`, `POLA_CLUSTER`,
  `PERBANDINGAN_METODE`, `TABEL_SILANG`, `SILHOUETTE_PER_CLUSTER`, centroid K-Means, pusat Agglomerative, profil,
  per wilayah, anggota tiap cluster, `PILIH_K_KMEANS`, `PILIH_K_AGGLO`, `PARAMETER`, `JEJAK_PERSIAPAN`, `DATA_DIHAPUS`,
  kamus kolom, arti atribut, kamus istilah.
- **CSV:** hasil akhir, centroid K-Means, pola cluster (UTF-8 BOM agar terbuka rapi di Excel).

## Penelusuran data

- Data asli tidak pernah diubah; semua proses memakai salinan di memori.
- Setiap baris hasil membawa `ID_Baris_Asli` = nomor baris di file Excel sumber (baris 1 = judul kolom).
- Jika tahap awal diulang, hasil tahap sesudahnya otomatis dihapus. Sidik data dicatat agar K-Means dan
  Agglomerative dipastikan memakai data yang sama.
