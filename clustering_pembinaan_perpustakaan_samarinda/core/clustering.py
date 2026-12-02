"""Fungsi inti clustering (tanpa Streamlit, sehingga mudah diuji dan ditelusuri).

K-Means dan Agglomerative selalu menerima matriks X yang sama (hasil Data Preparation),
sehingga perbandingan keduanya adil.
"""
import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import dendrogram, linkage
from sklearn.cluster import AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_samples, silhouette_score

# Warna cluster (aman untuk buta warna, tidak mencolok). Cluster 1 = terendah.
WARNA = ["#D55E00", "#E69F00", "#009E73", "#0072B2",
         "#CC79A7", "#56B4E9", "#7F7F7F", "#B8A400", "#8C564B", "#17BECF"]

# Parameter tetap: sama untuk seluruh halaman, ditampilkan di aplikasi, dan dicatat pada berkas unduhan.
K_MIN, K_MAKS = 2, 10  # rentang K yang diuji (Elbow juga menghitung K = 1 sebagai titik awal)
N_INIT = 100           # K-Means: jumlah percobaan titik awal, diambil hasil inertia terkecil
SEED = 42              # K-Means: angka acak tetap agar hasil selalu sama
LINKAGE = "ward"       # Agglomerative: meminimalkan kenaikan sebaran di dalam cluster (selaras dengan K-Means)
METRIK = "euclidean"   # jarak yang dipakai kedua metode

BATAS_KECIL = 5.0      # cluster dengan anggota < 5% data dianggap terlalu kecil
BATAS_DOMINAN = 40.0   # cluster dengan anggota > 40% data dianggap terlalu dominan (sebaran timpang)
BATAS_BESAR = BATAS_DOMINAN
BATAS_NEGATIF = 10.0   # lebih dari 10% anggota bernilai silhouette negatif perlu diperhatikan


def nama_status(k):
    """Nama status tiap cluster. Nomor 1 = nilai atribut terendah."""
    if k == 4:
        return {1: "Perlu Perhatian", 2: "Kurang", 3: "Sedang", 4: "Baik"}
    return {i: f"Cluster {i}" for i in range(1, k + 1)}


def urutkan_label(X, labels):
    """Beri nomor cluster 1..k berdasarkan rata-rata nilai atribut (terendah = 1).

    Algoritma clustering memberi nomor acak. Dengan diurutkan, nomor cluster
    bisa dibandingkan antar algoritma dan bermakna (1 rendah ... k tinggi).
    """
    labels = np.asarray(labels)
    ids = np.unique(labels)
    rata = {i: float(X[labels == i].mean()) for i in ids}
    urut = sorted(ids, key=lambda i: rata[i])
    peta = {lama: baru for baru, lama in enumerate(urut, start=1)}
    return np.array([peta[x] for x in labels], dtype=int)


def jalankan_kmeans(X, k, n_init=N_INIT, seed=SEED):
    model = KMeans(n_clusters=k, n_init=n_init, random_state=seed)
    return urutkan_label(X, model.fit_predict(X))


def jalankan_agglomerative(X, k, linkage=LINKAGE):
    model = AgglomerativeClustering(n_clusters=k, linkage=linkage)
    return urutkan_label(X, model.fit_predict(X))


def jumlah_kuadrat_dalam(X, label):
    """Jumlah jarak kuadrat tiap data ke rata-rata clusternya (sama dengan inertia pada K-Means)."""
    label = np.asarray(label)
    return float(sum(((X[label == c] - X[label == c].mean(axis=0)) ** 2).sum() for c in np.unique(label)))


def evaluasi(X, labels):
    """Silhouette rata-rata (data sudah dinormalisasi)."""
    n = len(np.unique(labels))
    if n < 2 or n >= len(X):
        return {"Silhouette": np.nan}
    return {"Silhouette": float(silhouette_score(X, labels))}


def nilai_silhouette(X, labels):
    """Nilai silhouette setiap data (dasar silhouette plot)."""
    return silhouette_samples(X, labels)


def _ukuran(labels):
    n = len(labels)
    hitung = np.bincount(np.asarray(labels))
    hitung = hitung[hitung > 0]
    return int(hitung.min()), hitung.min() / n * 100, int(hitung.max()), hitung.max() / n * 100


def _baris_sapu(X, k, labels):
    s = silhouette_samples(X, labels)
    kecil, p_kecil, besar, p_besar = _ukuran(labels)
    return {"K": k, "Silhouette": float(s.mean()), "Anggota terkecil": kecil, "Persen terkecil": p_kecil,
            "Anggota terbesar": besar, "Persen terbesar": p_besar, "Silhouette negatif": int((s < 0).sum())}


def sapu_kmeans(X, k_maks=K_MAKS, n_init=N_INIT, seed=SEED):
    """Elbow dan Silhouette untuk K-Means pada K = 1 sampai k_maks, lengkap dengan ukuran cluster.

    Inertia = jumlah jarak kuadrat tiap data ke pusat clusternya (dasar grafik Elbow).
    """
    baris = [{"K": 1, "Inertia": float(((X - X.mean(axis=0)) ** 2).sum()), "Silhouette": np.nan}]
    label_k = {}
    for k in range(2, k_maks + 1):
        model = KMeans(n_clusters=k, n_init=n_init, random_state=seed).fit(X)
        label_k[k] = urutkan_label(X, model.labels_)
        baris.append({**_baris_sapu(X, k, label_k[k]), "Inertia": float(model.inertia_)})
    df = pd.DataFrame(baris)
    df["Penurunan inertia (%)"] = (df["Inertia"].shift(1) - df["Inertia"]) / df["Inertia"].shift(1) * 100
    kolom = ["K", "Inertia", "Penurunan inertia (%)", "Silhouette", "Anggota terkecil", "Persen terkecil",
             "Anggota terbesar", "Persen terbesar", "Silhouette negatif"]
    return df[kolom], label_k


def sapu_agglomerative(X, k_maks=K_MAKS, linkage_metode=LINKAGE):
    """Silhouette dan ukuran cluster Agglomerative pada K = 2 sampai k_maks."""
    baris, label_k = [], {}
    for k in range(2, k_maks + 1):
        label_k[k] = jalankan_agglomerative(X, k, linkage_metode)
        baris.append(_baris_sapu(X, k, label_k[k]))
    return pd.DataFrame(baris), label_k


def titik_siku(ks, nilai):
    """Letak siku pada kurva menurun: titik yang paling jauh di bawah garis lurus ujung-ke-ujung.

    Ini cara 'kneedle' yang sederhana. Hasilnya dipakai sebagai titik tengah kandidat, bukan jawaban tunggal.
    """
    ks = np.asarray(ks, dtype=float)
    y = np.asarray(nilai, dtype=float)
    if len(ks) < 3 or y.max() == y.min():
        return int(ks[0]), np.zeros(len(ks))
    xn = (ks - ks.min()) / (ks.max() - ks.min())
    yn = (y - y.min()) / (y.max() - y.min())
    jarak = (1 - xn) - yn
    return int(ks[int(np.argmax(jarak))]), jarak


def k_lonjakan(jarak_tabel):
    """K dengan lonjakan jarak penggabungan terbesar: menggabung K cluster menjadi K-1 jauh lebih mahal
    dibanding menggabung K+1 menjadi K."""
    t = jarak_tabel.sort_values("K").reset_index(drop=True)
    t["Lonjakan"] = t["Jarak_Penggabungan"] - t["Jarak_Penggabungan"].shift(-1)
    t = t.dropna(subset=["Lonjakan"])
    return int(t.loc[t["Lonjakan"].idxmax(), "K"]), t


def rekomendasi_k(tabel, k_acuan, batas_kecil=BATAS_KECIL, batas_dominan=BATAS_DOMINAN):
    """Pilih K dari kandidat di sekitar titik acuan (siku/lonjakan) dengan aturan bertahap yang tertulis.

    1. Kandidat = K acuan serta satu K di kiri dan kanannya (bukan hanya satu titik).
    2. Syarat ukuran minimum: K yang punya cluster < batas_kecil % data gugur (kelompok terlalu tipis untuk dibina).
    3. Syarat sebaran: dari yang tersisa, utamakan K yang cluster terbesarnya <= batas_dominan % data
       (tidak ada satu cluster yang mendominasi).
    4. Dari K yang memenuhi, pilih Silhouette rata-rata tertinggi. Jika tidak ada yang memenuhi syarat sebaran,
       pilih Silhouette tertinggi dari yang tersisa dan tandai bahwa sebarannya masih timpang.

    Silhouette tertinggi sengaja tidak menjadi satu-satunya dasar: nilainya bisa tinggi walaupun satu cluster
    sangat besar.
    """
    ada = set(tabel["K"].astype(int))
    kandidat = [k for k in (k_acuan - 1, k_acuan, k_acuan + 1) if k >= 2 and k in ada]
    if not kandidat:
        kandidat = sorted(ada)[:3]
    sub = tabel[tabel["K"].isin(kandidat)].set_index("K")
    lolos = [k for k in kandidat if sub.loc[k, "Persen terkecil"] >= batas_kecil]
    dasar = lolos if lolos else kandidat
    seimbang = [k for k in dasar if sub.loc[k, "Persen terbesar"] <= batas_dominan]
    pilih = int(max(seimbang or dasar, key=lambda k: sub.loc[k, "Silhouette"]))
    return {"acuan": int(k_acuan), "kandidat": kandidat, "lolos": lolos, "seimbang": seimbang,
            "rekomendasi": pilih, "masih_timpang": not seimbang,
            "terkecil": {k: (int(sub.loc[k, "Anggota terkecil"]), float(sub.loc[k, "Persen terkecil"]))
                         for k in kandidat},
            "terbesar": {k: (int(sub.loc[k, "Anggota terbesar"]), float(sub.loc[k, "Persen terbesar"]))
                         for k in kandidat}}


def k_diperiksa(tabel, rek):
    """K yang diperiksa sebarannya: kandidat di sekitar titik acuan + K dengan Silhouette rata-rata tertinggi.

    K dengan Silhouette tertinggi ikut diperiksa agar terlihat langsung mengapa K itu dipilih atau tidak."""
    d = tabel.dropna(subset=["Silhouette"])
    terbaik = int(d.loc[d["Silhouette"].idxmax(), "K"])
    return sorted(set(rek["kandidat"]) | {terbaik}), terbaik


def k_terbaik_lolos(tabel, batas_kecil=BATAS_KECIL, batas_dominan=BATAS_DOMINAN):
    """Dari seluruh K yang diuji: K yang lolos syarat ukuran dan sebaran, serta Silhouette tertinggi di antaranya."""
    d = tabel.dropna(subset=["Silhouette"])
    lolos = d[(d["Persen terkecil"] >= batas_kecil) & (d["Persen terbesar"] <= batas_dominan)]
    if lolos.empty:
        return [], None
    return [int(k) for k in lolos["K"]], int(lolos.loc[lolos["Silhouette"].idxmax(), "K"])


def ringkasan_silhouette(nilai, labels, status=None):
    """Ringkasan silhouette per cluster: jumlah anggota, rata-rata, nilai negatif, dan catatan."""
    labels = np.asarray(labels)
    n = len(labels)
    baris = []
    for c in sorted(np.unique(labels)):
        v = nilai[labels == c]
        persen = len(v) / n * 100
        neg = int((v < 0).sum())
        catatan = []
        if persen < BATAS_KECIL:
            catatan.append(f"terlalu kecil (< {BATAS_KECIL:.0f}% data)")
        if persen > BATAS_BESAR:
            catatan.append(f"terlalu dominan (> {BATAS_DOMINAN:.0f}% data)")
        if neg / len(v) * 100 > BATAS_NEGATIF:
            catatan.append("banyak anggota bernilai negatif")
        if v.mean() < 0.25:
            catatan.append("anggota kurang kompak")
        baris.append({"Cluster": int(c), **({"Status": status[int(c)]} if status else {}),
                      "Jumlah anggota": len(v), "Persen": persen, "Silhouette rata-rata": float(v.mean()),
                      "Silhouette terendah": float(v.min()), "Anggota negatif": neg,
                      "Catatan": "; ".join(catatan).capitalize() if catatan else "Wajar"})
    return pd.DataFrame(baris)


def hitung_centroid(df_fitur, X, labels, nama_fitur):
    """Centroid = rata-rata anggota tiap cluster (satuan asli & terstandarisasi)."""
    labels = np.asarray(labels)
    asli = df_fitur[nama_fitur].copy().reset_index(drop=True)
    asli["Cluster"] = labels
    c_asli = asli.groupby("Cluster")[nama_fitur].mean()
    c_std = pd.DataFrame(X, columns=nama_fitur)
    c_std["Cluster"] = labels
    c_std = c_std.groupby("Cluster")[nama_fitur].mean()
    jumlah = pd.Series(labels).value_counts().sort_index()
    c_asli.insert(0, "Jumlah_Anggota", jumlah.reindex(c_asli.index).values)
    c_std.insert(0, "Jumlah_Anggota", jumlah.reindex(c_std.index).values)
    return c_asli.reset_index(), c_std.reset_index()


def tabel_silang(label_km, label_ag):
    return pd.crosstab(pd.Series(label_km, name="K-Means"), pd.Series(label_ag, name="Agglomerative"))


def _fmt_ukuran(n, persen):
    return f"{n} ({persen:.1f}%)".replace(".", ",")


def banding_metode(X, label_km, label_ag):
    """Perbandingan dua metode pada data, atribut, dan normalisasi yang sama. Tidak ada penggabungan hasil.

    Jumlah cluster (K) masing-masing metode dipilih dari evaluasinya sendiri sehingga boleh berbeda.
    """
    s_km, s_ag = silhouette_samples(X, label_km), silhouette_samples(X, label_ag)
    u_km, u_ag = _ukuran(label_km), _ukuran(label_ag)
    k_km, k_ag = len(np.unique(label_km)), len(np.unique(label_ag))
    n = len(X)
    sama_k = k_km == k_ag
    sama = float((np.asarray(label_km) == np.asarray(label_ag)).mean() * 100) if sama_k else np.nan
    baris = [
        ("Jumlah cluster (K)", k_km, k_ag, "Masing-masing dipilih dari evaluasinya sendiri (Tahap 5A dan 5B)"),
        ("Silhouette rata-rata", s_km.mean(), s_ag.mean(),
         "Makin besar makin baik" + ("" if sama_k else ". Karena K berbeda, bandingkan hanya sebagai gambaran")),
        ("Anggota dengan silhouette negatif", int((s_km < 0).sum()), int((s_ag < 0).sum()),
         "Makin sedikit makin baik (anggota yang lebih mirip cluster lain)"),
        ("Cluster terkecil", _fmt_ukuran(u_km[0], u_km[1]), _fmt_ukuran(u_ag[0], u_ag[1]),
         f"Kurang dari {BATAS_KECIL:.0f}% data ({n * BATAS_KECIL / 100:.0f} anggota) dianggap terlalu kecil"),
        ("Cluster terbesar", _fmt_ukuran(u_km[2], u_km[3]), _fmt_ukuran(u_ag[2], u_ag[3]),
         f"Lebih dari {BATAS_DOMINAN:.0f}% data ({n * BATAS_DOMINAN / 100:.0f} anggota) dianggap terlalu dominan"),
        ("Jumlah kuadrat dalam cluster", jumlah_kuadrat_dalam(X, label_km), jumlah_kuadrat_dalam(X, label_ag),
         "Makin kecil makin rapat (untuk K-Means sama dengan inertia)"
         + ("" if sama_k else ". Tidak adil dibandingkan: K yang lebih besar otomatis lebih kecil")),
        ("Punya centroid", "Ya", "Tidak (pusat dihitung dari rata-rata anggota)", "Centroid memudahkan membaca ciri cluster"),
    ]
    tabel = pd.DataFrame(baris, columns=["Ukuran", "K-Means", "Agglomerative", "Cara membaca"])
    return tabel, {"ari": float(adjusted_rand_score(label_km, label_ag)), "sama_persen": sama, "sama_k": sama_k,
                   "k_km": k_km, "k_ag": k_ag,
                   "sil_km": float(s_km.mean()), "sil_ag": float(s_ag.mean()),
                   "neg_km": int((s_km < 0).sum()), "neg_ag": int((s_ag < 0).sum()),
                   "pk_km": float(u_km[1]), "pb_km": float(u_km[3]),
                   "pk_ag": float(u_ag[1]), "pb_ag": float(u_ag[3])}


def pohon_hirarki(X, linkage_metode=LINKAGE):
    """Pohon penggabungan (dasar dendrogram). Jarak Euclidean, sama dengan yang dipakai pada clustering."""
    return linkage(X, method=linkage_metode, metric="euclidean")


def data_dendrogram(pohon, p=30):
    """Koordinat garis dendrogram yang diringkas (p kelompok terakhir), tanpa menggambar."""
    d = dendrogram(pohon, truncate_mode="lastp", p=p, no_plot=True)
    return d["icoord"], d["dcoord"], d["ivl"]


def jarak_penggabungan(pohon, k_maks):
    """Jarak penggabungan saat K turun dari k ke k-1 (padanan 'Elbow' untuk metode hirarki)."""
    n = len(pohon) + 1
    return pd.DataFrame({"K": list(range(2, k_maks + 1)),
                         "Jarak_Penggabungan": [float(pohon[n - k, 2]) for k in range(2, k_maks + 1)]})


def ambang_potong(pohon, k):
    """Tinggi garis yang memotong dendrogram menjadi k cluster."""
    n = len(pohon) + 1
    return float((pohon[n - k - 1, 2] + pohon[n - k, 2]) / 2)


def proyeksi_2d(X, nama_fitur=None):
    """Ringkas data ke 2 dimensi (PCA) hanya untuk keperluan grafik.

    Mengembalikan (koordinat, varians, muatan). Muatan menunjukkan atribut yang paling membentuk tiap komponen.
    """
    nama_fitur = list(nama_fitur) if nama_fitur is not None else [f"Atribut {i + 1}" for i in range(X.shape[1])]
    if X.shape[1] < 2:
        return np.column_stack([X[:, 0], np.zeros(len(X))]), (1.0, 0.0), pd.DataFrame()
    pca = PCA(n_components=2, random_state=0)
    koordinat = pca.fit_transform(X)
    muatan = pd.DataFrame(pca.components_.T, index=nama_fitur, columns=["Komponen 1", "Komponen 2"])
    return koordinat, tuple(pca.explained_variance_ratio_), muatan


BATAS_SELISIH_SILHOUETTE = 0.02


def _pelanggaran(info, m):
    """Jumlah syarat sebaran yang dilanggar sebuah metode: cluster terlalu kecil dan cluster terlalu dominan."""
    return int(info[f"pk_{m}"] < BATAS_KECIL) + int(info[f"pb_{m}"] > BATAS_DOMINAN)


def pilih_acuan(info):
    """Tentukan metode acuan status dari hasil banding_metode, dengan aturan yang bisa dijelaskan.

    1. Metode dengan pelanggaran syarat sebaran lebih sedikit dipilih (cluster < 5% atau > 40% data).
    2. Jika sama, dan K kedua metode sama: selisih Silhouette >= 0,02 -> Silhouette lebih tinggi; selisih lebih
       kecil -> anggota bernilai negatif lebih sedikit; masih sama -> K-Means.
    3. Jika sama, tetapi K berbeda: K-Means, karena Silhouette tidak adil dibandingkan antar K yang berbeda dan
       K-Means memiliki centroid yang jelas.
    """
    f = lambda x: f"{x:.3f}".replace(".", ",")  # noqa: E731
    p = lambda x: f"{x:.1f}".replace(".", ",")  # noqa: E731
    v_km, v_ag = _pelanggaran(info, "km"), _pelanggaran(info, "ag")
    if v_km != v_ag:
        acuan = "K-Means" if v_km < v_ag else "Agglomerative"
        kode = "km" if acuan == "K-Means" else "ag"
        lain = "ag" if acuan == "K-Means" else "km"
        nama_lain = "Agglomerative" if acuan == "K-Means" else "K-Means"
        masalah = []
        if info[f"pb_{lain}"] > BATAS_DOMINAN:
            masalah.append(f"cluster terbesarnya {p(info[f'pb_{lain}'])}% data (batas {BATAS_DOMINAN:.0f}%)")
        if info[f"pk_{lain}"] < BATAS_KECIL:
            masalah.append(f"cluster terkecilnya {p(info[f'pk_{lain}'])}% data (batas {BATAS_KECIL:.0f}%)")
        alasan = (f"Hasil {acuan} memenuhi syarat sebaran lebih baik: cluster terbesar {p(info[f'pb_{kode}'])}%, "
                  f"terkecil {p(info[f'pk_{kode}'])}%. Hasil {nama_lain} " + " dan ".join(masalah) + ".")
        return acuan, alasan
    if not info["sama_k"]:
        return "K-Means", (f"Syarat sebaran kedua metode setara, sedangkan K berbeda (K-Means {info['k_km']}, "
                           f"Agglomerative {info['k_ag']}) sehingga Silhouette tidak adil dibandingkan langsung. "
                           "K-Means dipilih karena memiliki centroid yang jelas untuk membaca ciri cluster.")
    selisih = info["sil_ag"] - info["sil_km"]
    if abs(selisih) >= BATAS_SELISIH_SILHOUETTE:
        acuan = "Agglomerative" if selisih > 0 else "K-Means"
        alasan = (f"Syarat sebaran setara. Silhouette {acuan} lebih tinggi dengan selisih {f(abs(selisih))} "
                  f"(batas setara {f(BATAS_SELISIH_SILHOUETTE)}).")
    elif info["neg_km"] != info["neg_ag"]:
        acuan = "K-Means" if info["neg_km"] < info["neg_ag"] else "Agglomerative"
        alasan = (f"Syarat sebaran setara dan selisih Silhouette hanya {f(abs(selisih))} (di bawah "
                  f"{f(BATAS_SELISIH_SILHOUETTE)}), jadi kedua metode dianggap setara. Pertimbangan berikutnya adalah "
                  f"jumlah anggota bernilai silhouette negatif: K-Means {info['neg_km']}, Agglomerative "
                  f"{info['neg_ag']}. {acuan} lebih sedikit.")
    else:
        acuan = "K-Means"
        alasan = (f"Syarat sebaran setara, selisih Silhouette hanya {f(abs(selisih))}, dan jumlah anggota negatif sama, "
                  "jadi K-Means dipilih karena memiliki centroid yang jelas untuk membaca ciri cluster.")
    return acuan, alasan


def periksa_matriks(X):
    """Periksa matriks data siap-cluster sebelum divisualisasikan: nilai kosong dan tak hingga.

    Nilai negatif pada data terstandarisasi VALID (di bawah rata-rata) dan tidak diubah.
    """
    X = np.asarray(X, dtype=float)
    return {"kosong": int(np.isnan(X).sum()), "tak_hingga": int(np.isinf(X).sum()),
            "negatif": int((X < 0).sum()), "minimum": float(np.nanmin(X)), "maksimum": float(np.nanmax(X)),
            "baris": int(X.shape[0]), "kolom": int(X.shape[1])}


def tabel_ukuran_cluster(label, status=None):
    """Jumlah dan persentase anggota tiap cluster (dasar pemeriksaan sebaran)."""
    label = np.asarray(label)
    n = len(label)
    baris = []
    for c in sorted(np.unique(label)):
        j = int((label == c).sum())
        baris.append({"Cluster": int(c), **({"Status": status[int(c)]} if status else {}),
                      "Jumlah anggota": j, "Persen": j / n * 100})
    return pd.DataFrame(baris)


