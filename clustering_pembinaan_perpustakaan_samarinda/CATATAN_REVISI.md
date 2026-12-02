# Catatan Revisi

## Revisi 7: file Data_Cluster_Pembinaan.xlsx (data asli dan data olahan dalam satu file)
- **Masalah:** pada file `Data_Cluster_Pembinaan.xlsx` sheet data asli (DABASE) punya judul kolom di baris pertama, tanpa baris
  judul/catatan di atasnya. Aplikasi hanya mengenali sheet asli bila judul berada di bawah baris pertama, sehingga DABASE tidak
  terdeteksi dan perbandingan data asli vs olahan tidak muncul.
- **Perbaikan:** `tampak_data_asli` di `core/perbandingan.py` kini mengenali sheet asli dari adanya judul NAMA LEMBAGA dan jumlah
  kolom yang banyak (>= 20), di baris pertama maupun di bawahnya. Format lama (Database_Pendataan_Perpustakaan) tetap terbaca.
- **Satu file saja:** cukup unggah `Data_Cluster_Pembinaan.xlsx` di Tahap 2. Sheet DABASE (data asli, 264 baris, 77 kolom),
  Cluster_Pembinaan (data olahan, 257 baris, 11 kolom) dan Latitude & Longitude (koordinat) terpilih otomatis.
- **Data contoh:** `data/Data_Cluster_Pembinaan.xlsx` menggantikan file lama.
- **Hasil tidak berubah:** perbandingan 264 vs 257 baris (251 nama sama, 5 diperbaiki, 8 hanya di data asli, 1 hanya di data olahan);
  clustering K-Means K = 5 (Silhouette 0,309) dan Agglomerative K = 4 (Silhouette 0,340) pada 255 lembaga.

## Revisi 6: satu file berisi data asli dan data olahan, plus perbandingan
- **Satu file Excel** (`data/Database_Pendataan_Perpustakaan.xlsx`) berisi tiga sheet: DATA CLUSTER PEMBINAAN (data olahan,
  diperbaiki namun belum dibersihkan; kolom A sampai K), DABASE (data asli dari perpustakaan, judul kolom dua baris) dan LATLONG.
- **Tahap 2:** pilihan sheet data olahan, sheet data asli (dikenali otomatis dari judul NAMA LEMBAGA yang bertingkat) dan sheet
  koordinat. Data asli tidak dipakai untuk clustering. File satu sheet (tanpa data asli) tetap bisa dipakai.
- **Tahap 3:** tab baru "Data asli vs olahan" (`core/perbandingan.py`): lembaga dicocokkan lewat nama (nama persis, lalu nama yang
  mirip di kecamatan yang sama), lalu sembilan kolom yang sama dibandingkan. Hasil: 264 baris asli, 257 baris olahan, 251 nama sama,
  5 nama diperbaiki, 8 hanya di data asli, 1 hanya di data olahan. Nilai berbeda: 242 (159 diubah, 82 diisi, 1 dikosongkan);
  terbanyak pada JUMLAH RUANGAN (137), STATUS GEDUNG (63), KEPALA PERPUSTAKAAN (30) dan KATEGORI 2 (11).
- **Hasil clustering tidak berubah** (K-Means K = 5, Silhouette 0,309; Agglomerative K = 4, Silhouette 0,340; 255 lembaga).
- Sheet parameter pada Excel hasil mencatat sheet data asli dan jumlah barisnya.

## Revisi 5: data yang diunggah adalah data mentah
- **Arahan dosen:** di Data Acquisition harus data asli; pembersihan dilakukan di Data Preparation.
- **Data:** `data/data_mentah.xlsx` berisi sheet DATA_MENTAH (kolom A sampai K saja, 257 baris, 11 kolom, tanpa kolom
  hasil olahan Excel dan tanpa kolom L yang kosong) dan sheet LATLONG. File lama `data_cleaning_v3_coba_coba.xlsx` dihapus.
- **Tahap 4:** bagian baru "Pembentukan atribut dari data mentah" (fungsi `tambah_turunan` di `core/preparation.py`):
  pembatasan persentil 95, skala log, kode akreditasi A/B/C/belum, atribut 0/1. Aturannya diuji sama dengan rumus Excel
  (matriks data hasil Z-score identik, 255 baris). Sel kosong tidak diisi saat pembentukan atribut; penanganannya tetap di
  bagian Penanganan data kotor (kunjungan kosong dihapus, akreditasi perpustakaan kosong diisi modus). Median Excel
  (12) untuk 2 baris kunjungan kosong tidak ikut terbawa.
- **Tahap 2 dan 3:** aplikasi mendeteksi file data mentah. Data Understanding menampilkan 5 kolom mentah yang menjadi
  atribut clustering; statistik biner/kode dibuat di Tahap 4.
- **Kompatibilitas:** file lama yang sudah berisi kolom turunan tetap terbaca, dengan peringatan di Tahap 2.
- Tampilan kolom keterangan "Akreditasi perpustakaan" di hasil akhir ikut terisi modus yang sama untuk 10 sel kosong.

## Revisi 4: catatan dosen (UI, normalisasi, pemisahan 5A/5B, pemilihan K)
- **Tahap 5 dipisah** menjadi dua submenu di sidebar, **A. K-Means** dan **B. Agglomerative**, masing-masing halaman
  tersendiri (`tahap/t5a_kmeans.py`, `tahap/t5b_agglomerative.py`). Bagian yang sama ada di `tahap/t5_bersama.py`.
  File lama `t5_clustering.py` dihapus.
- **Kemunculan hasil:** penjelasan metode dan alur evaluasi tampil langsung. Grafik evaluasi dan hasil muncul setelah
  tombol Jalankan K-Means / Jalankan Agglomerative ditekan, dan tersimpan di `session_state`.
- **Normalisasi:** hanya Z-score (pilihan Min-Max dihapus), dengan alasan singkat di Tahap 4. Tabel parameter kedua
  metode ditampilkan di 5A dan 5B. Parameter (n_init = 100, random_state = 42, linkage ward) dibuat tetap.
- **Evaluasi K:** tabel inertia dari model K-Means yang benar-benar dilatih, kandidat K, sebaran anggota (jumlah dan
  persen, PCA 2 dimensi), Silhouette Plot (nilai negatif ditampilkan), tabel keputusan, dan perbandingan langsung
  K = 4 dan K = 5. Aturan pemilihan K ditambah syarat sebaran (cluster < 5% gugur, cluster > 40% tidak diutamakan).
- **K per metode boleh berbeda.** Tahap 6 disesuaikan: perbandingan memakai ARI dan tabel silang bila K berbeda;
  aturan metode acuan memeriksa syarat sebaran lebih dulu.
- **Navigasi sidebar** dibuat dari tombol bergaya daftar (tanpa radio button): menu aktif berlatar biru lembut dengan
  titik navy di kanan, submenu A/B menjorok dengan garis vertikal tipis. Palet navy: `#1e3a8a` (aksen) dan `#172554` (tombol).
- **Tampilan:** penjelasan tanpa expander, kartu penjelasan singkat, judul bagian bernomor, CSS dirapikan, grafik
  diberi judul, label sumbu, dan legenda (dendrogram dan Silhouette Plot kini punya legenda).
- **Dataset:** file `data/data_cleaning_v3_coba_coba.xlsx` diunggah di Tahap 2 (tidak dibaca otomatis).
  Isi dataset tidak diubah.

## Revisi 3: catatan dosen (bimbingan)
- **Data Acquisition:** bagian hasil clustering lama sudah tidak ada; folder `arsip/` berisi hasil lama dihapus.
  Jumlah data ditulis jelas: 257 baris data lembaga, 26 kolom.
- **Data Understanding:** tab dibuat lebih besar dan bernomor, ada kalimat petunjuk di atasnya, dan setiap tab diawali
  judul. Kolom kosong `Unnamed: 11` ditampilkan sebagai "(kolom L tanpa judul)". Tabel statistik numerik diberi kolom
  keterangan. Tab Data kotor berisi tabel ringkas "Mengapa hanya 5 dari 26 atribut": 26 kolom dikelompokkan menurut
  alasannya (jumlahnya 26), rincian per atribut dipindah ke expander.
- **Data Preparation:** ditambah "Dasar penanganan nilai kosong": akreditasi perpustakaan kosong diisi modus (81,8%
  data + dasar logis), kunjungan kosong dihapus karena modus tidak mewakili (modus hanya 16,1% data; di jenjang SMA tidak
  ada modus tunggal). Median tidak dipakai.
- **Data Clustering:** urutan pemilihan K diubah: (A) Elbow, kandidat ditandai kotak dan K terpilih kotak oranye;
  (B) periksa sebaran setiap kandidat: jumlah anggota + sebaran PCA 2 dimensi dulu, lalu silhouette plot, baru
  Silhouette rata-rata; K dengan Silhouette tertinggi (K = 9 K-Means, K = 10 Agglomerative) ikut diperiksa agar terlihat
  mengapa tidak dipilih; (C) grafik Silhouette rata-rata menandai K yang punya cluster < 5%. Dasar pemilihan menjelaskan
  bahwa dari semua K tanpa cluster terlalu kecil, Silhouette tertinggi tetap K = 4, untuk kedua metode (tidak ada
  konflik).
- **Interpretation:** kata "gabungan" dihilangkan dari penjelasan; hasil kedua metode hanya dibandingkan.
  Cluster_Akhir dijelaskan sebagai cluster metode acuan, bukan gabungan. Ditambah catatan cara membaca rata-rata
  atribut biner (proporsi) dan kode akreditasi pada tabel centroid.

## Revisi 2: penyederhanaan + data v3
- Data diganti dengan `data_cleaning_v3_coba_coba.xlsx` (26 kolom, nama kolom baru). Isi datanya sama dengan v2,
  sehingga hasil clustering tidak berubah.
- **Data Understanding** dibuat ringkas: 8 tabel (sebelumnya 20). Pengecekan rumus Excel, tabel IQR, tabel kategori
  teks, dan grafik korelasi dihapus karena tidak diminta dosen.
- **Data Preparation** dibuat ringkas: satu tabel penanganan dengan satu aturan (angka kosong → hapus baris; kategori
  kosong → modus; tanpa median). Delapan pilihan penanganan per temuan dihapus.
- **Data Clustering**: tabel lengkap K = 1–10, keterangan sumbu PCA, dan tabel pemeriksaan konsistensi dihapus
  (diganti satu kalimat).

## Isi yang dipertahankan sesuai arahan dosen
- Statistik deskriptif dipisah: numerik (rata-rata, dst.), biner (jumlah dan % nilai 0/1), kode akreditasi (frekuensi).
- KEPALA_PERPUS_TERDATA tidak ditampilkan dan tidak dipakai.
- Arti kode akreditasi: A = 3, B = 2, C = 1, belum = 0 (dari rumus Excel).
- Data kotor: nilai kosong, duplikat, nilai tidak valid, data mencurigakan; alasan 26 atribut → 5 atribut.
- Elbow dan Silhouette dengan kandidat K, silhouette plot, PCA dengan centroid, perbandingan K-Means dan
  Agglomerative tanpa Ensemble.

## Hasil (255 lembaga, K = 4)
| | K-Means | Agglomerative |
|---|---|---|
| Silhouette | 0,333 | 0,340 |
| Anggota negatif | 11 | 13 |
| Anggota cluster 1–4 | 44 / 55 / 121 / 35 | 33 / 58 / 123 / 41 |
