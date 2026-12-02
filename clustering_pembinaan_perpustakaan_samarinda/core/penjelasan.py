"""Teks penjelasan yang selalu tampil langsung (tanpa expander atau tombol).

Dibuat singkat: tujuan, proses, cara membaca, dan alasan pemilihan, supaya mudah dipakai saat presentasi
dan bimbingan.
"""
from . import clustering as C

NORMALISASI = [
    ("Tujuan", "Menyamakan skala atribut agar atribut berangka besar tidak mendominasi perhitungan jarak."),
    ("Proses", "Setiap atribut dihitung ulang: (nilai - rata-rata) / simpangan baku, sehingga berpusat di 0 dengan "
               "simpangan baku 1. Nilai negatif berarti di bawah rata-rata dan itu valid."),
    ("Cara membaca", "0 = rata-rata seluruh lembaga; +1 = satu simpangan baku di atas rata-rata."),
    ("Alasan memilih Z-score", "Atribut berbeda skala (log, biner 0/1, kode akreditasi 0-3), sedangkan K-Means dan "
                               "Agglomerative sama-sama memakai jarak Euclidean. Z-score membuat tiap atribut "
                               "berbobot sama. Hanya satu metode dipakai agar kedua metode memakai data yang persis "
                               "sama."),
]

KMEANS = [
    ("Tujuan", "Mengelompokkan lembaga yang kondisinya mirip ke dalam K kelompok, masing-masing dengan satu titik "
               "pusat (centroid)."),
    ("Proses", "Pusat ditempatkan, tiap lembaga masuk ke pusat terdekat, pusat digeser ke rata-rata anggotanya, "
               f"lalu diulang sampai stabil. Dicoba {C.N_INIT} kali dari titik awal berbeda; diambil yang inertia-nya "
               "terkecil."),
    ("Cara membaca hasil", "Centroid = rata-rata nilai atribut anggota cluster. Membandingkan centroid menunjukkan "
                           "apa yang membedakan antar cluster."),
    ("Alasan memilih metode", "Cepat dan hasilnya mudah dijelaskan lewat centroid. K harus ditentukan lebih dulu, "
                              "sehingga perlu evaluasi K."),
]

AGGLO = [
    ("Tujuan", "Mengelompokkan lembaga yang kondisinya mirip secara bertahap, sehingga terlihat bagaimana kelompok "
               "terbentuk."),
    ("Proses", "Tiap lembaga dimulai sebagai kelompok sendiri, lalu dua kelompok terdekat digabung berulang sampai "
               f"menyatu. Pohon penggabungan ini disebut dendrogram. Linkage {C.LINKAGE}, jarak Euclidean."),
    ("Cara membaca hasil", "Garis penggabungan tinggi = dua kelompok yang digabung sangat berbeda. Memilih K berarti "
                           "memotong pohon pada ketinggian tertentu."),
    ("Alasan memilih metode", "Tidak butuh K di awal dan hasilnya selalu sama. Ward meminimalkan kenaikan sebaran "
                              "di dalam cluster, sama dengan tujuan K-Means, sehingga adil dibandingkan."),
]

_SEBARAN = ("3. Jumlah anggota dan sebaran", "Memeriksa cluster yang terlalu kecil atau terlalu dominan.",
            "Batang = persen anggota tiap cluster. Garis putus-putus = batas 5% dan 40%.")
_SILHOUETTE = ("4. Silhouette Plot dan Score", "Menilai seberapa pas tiap lembaga di clusternya.",
               "Batang ke kanan = cocok; ke kiri (negatif) = lebih mirip cluster lain. Garis putus-putus = rata-rata.")
_PENENTUAN = ("5. Penentuan K terbaik", "Memutuskan K dari gabungan langkah di atas.",
              "Silhouette tertinggi tidak otomatis menang bila sebarannya timpang.")

ALUR_KMEANS = [
    ("1. Elbow dan inertia", "Mencari K tempat penurunan inertia mulai melandai.",
     "Inertia selalu turun bila K naik. Cari titik siku; K di kiri dan kanannya ikut jadi kandidat."),
    ("2. Kandidat K", "Menyempitkan K yang dibandingkan.", "Kandidat = titik siku dan satu K di kiri-kanannya."),
    _SEBARAN, _SILHOUETTE, _PENENTUAN,
]

ALUR_AGGLO = [
    ("1. Dendrogram dan jarak penggabungan", "Melihat urutan penggabungan dan jaraknya.",
     "Makin tinggi garis, makin berbeda dua kelompok yang digabung. Lonjakan terbesar menandai K yang alami."),
    ("2. Kandidat K", "Menyempitkan K yang dibandingkan.",
     "Kandidat = K di lonjakan terbesar dan satu K di kiri-kanannya."),
    _SEBARAN, _SILHOUETTE, _PENENTUAN,
]

ATURAN_K = (f"**Aturan pemilihan K:** (1) K dengan cluster di bawah {C.BATAS_KECIL:.0f}% data gugur karena terlalu "
            f"tipis; (2) dari sisanya diutamakan K yang cluster terbesarnya tidak lebih dari {C.BATAS_DOMINAN:.0f}% "
            "data; (3) dari yang memenuhi dipilih Silhouette tertinggi. Batas 5% dan 40% adalah patokan kerja "
            "penelitian ini, bukan angka baku; semua angkanya ditampilkan agar bisa dinilai.")
