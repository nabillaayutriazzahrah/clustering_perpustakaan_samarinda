"""Tahap 5, submenu A - Data Clustering: K-Means (halaman tersendiri).

Penjelasan metode dan alur evaluasi selalu tampil. Grafik evaluasi dan hasil clustering baru tampil setelah
tombol Jalankan K-Means ditekan, lalu tersimpan di session_state (tetap ada saat rerun atau pindah halaman).
"""
import streamlit as st

from core import clustering as C
from core import istilah
from core import penjelasan as J
from core import ui
from tahap import t5_bersama as B


def _evaluasi(X, k_maks):
    """Elbow dan Silhouette K-Means untuk K = 1..k_maks (dihitung dari data aktual, hasilnya di-cache)."""
    tabel, label_k = ui.hitung_sapu_kmeans(X, k_maks, C.N_INIT, C.SEED)
    k_siku, _ = C.titik_siku(tabel["K"], tabel["Inertia"])
    rek = C.rekomendasi_k(tabel.dropna(subset=["Silhouette"]), k_siku)
    return tabel, label_k, rek


def render():
    ui.judul(ui.H_KMEANS,
             "Data dikelompokkan dengan K-Means memakai data hasil Tahap 4. Nomor cluster diurutkan: "
             "1 = nilai atribut rata-rata terendah.")
    prep = B.ambil_prep()
    X = prep["X"]
    k_maks = min(C.K_MAKS, len(X) - 1)
    B.data_dan_parameter(prep, k_maks)

    ui.langkah("1", "Penjelasan metode K-Means")
    ui.kartu_penjelasan(J.KMEANS)

    ui.langkah("2", "Alur evaluasi dan pemilihan K", "Lima langkah yang akan ditampilkan setelah tombol ditekan.")
    ui.tabel_alur(J.ALUR_KMEANS)

    ui.langkah("3", "Jalankan K-Means", "Tombol ini menjalankan evaluasi K dan K-Means. Hasil tersimpan sampai data diubah.")
    mode, k_manual = B.kontrol_k("p_mode_km", "p_k_km", "K-Means")
    if st.button("Jalankan K-Means", type="primary"):
        with st.spinner("Menghitung Elbow, Silhouette, dan menjalankan K-Means..."):
            tabel, _, rek = _evaluasi(X, k_maks)
            k = rek["rekomendasi"] if mode == "auto" else int(k_manual)
            label = C.jalankan_kmeans(X, k, C.N_INIT, C.SEED)
            ui.hapus_hasil_mulai_dari("km_hasil")
            st.session_state["km_hasil"] = {
                "k": k, "mode": mode, "label": label, "n_init": C.N_INIT, "seed": C.SEED, "k_maks": k_maks,
                "inertia": C.jumlah_kuadrat_dalam(X, label), "silhouette": C.evaluasi(X, label)["Silhouette"],
                "sidik": prep["sidik"], "rek": rek}

    km = st.session_state.get("km_hasil")
    if not km:
        st.info("Belum ada hasil. Klik **Jalankan K-Means** untuk menampilkan evaluasi dan hasil clustering.")
        _penutup(prep)
        return

    tabel, label_k, rek = _evaluasi(X, k_maks)
    st.success(f"K-Means dijalankan dengan K = {km['k']} "
               f"({'rekomendasi evaluasi' if km['mode'] == 'auto' else 'dipilih sendiri'}).")

    # ---------------------------------------------------------------- evaluasi
    ui.langkah("4", "Elbow Method dan nilai inertia",
               f"K-Means dijalankan untuk K = 1 sampai {k_maks}; inertia dihitung dari tiap hasil clustering.")
    ui.grafik_elbow(tabel, rek)
    st.caption("Cara membaca: inertia selalu turun bila K naik. Titik siku adalah titik setelah penurunan mulai melandai.")
    d = tabel[["K", "Inertia", "Penurunan inertia (%)"]].copy()
    d["Penurunan inertia"] = d["Inertia"].shift(1) - d["Inertia"]
    d["Keterangan"] = ["Titik siku" if k == rek["acuan"] else "" for k in d["K"]]
    ui.tabel_rapi(d, desimal={"K": 0, "Inertia": 1, "Penurunan inertia (%)": 1, "Penurunan inertia": 1},
                  persen=["Penurunan inertia (%)"], sorot=list(d["K"] == rek["acuan"]), pendek=["K"])
    n_baris, n_atribut = len(X), X.shape[1]
    st.caption(f"Pemeriksaan: pada K = 1 inertia = jumlah baris x atribut = {n_baris} x {n_atribut} = "
               f"{n_baris * n_atribut} (data Z-score); tabel menunjukkan "
               f"{istilah.angka(tabel.loc[tabel['K'] == 1, 'Inertia'].iloc[0], 1)}. Nilai K lainnya berasal dari "
               "model K-Means yang dilatih pada data ini.")

    ui.langkah("5", "Penentuan kandidat K", "Titik siku ditambah satu K di kiri dan kanannya.")
    ui.catatan(f"Titik siku ada pada **K = {rek['acuan']}**, sehingga kandidat yang dibandingkan adalah "
               f"**K = {', '.join(map(str, rek['kandidat']))}** (bertanda kotak pada grafik Elbow).")
    B.tabel_kandidat_ringkas(tabel, rek, True)

    ui.langkah("6", "Pemeriksaan jumlah anggota dan sebaran cluster",
               "Batang = persen anggota tiap cluster. Garis putus-putus = batas 5% dan 40%.")
    B.pemeriksaan_sebaran(prep, tabel, label_k, rek, "K-Means", "centroid")

    ui.langkah("7", "Silhouette Plot dan Silhouette Score",
               "Batang ke kanan = cocok dengan clusternya; ke kiri (negatif) = lebih mirip cluster lain.")
    B.pemeriksaan_silhouette(prep, tabel, label_k, rek, "K-Means")

    ui.langkah("8", "Penentuan K terbaik", "Gabungan Elbow, sebaran anggota, dan Silhouette.")
    B.penentuan_k(tabel, rek, km["k"], True, "Titik siku Elbow")

    # ---------------------------------------------------------------- hasil
    ui.langkah("9", "Hasil K-Means", f"Hasil clustering dengan K = {km['k']}.")
    nilai = C.nilai_silhouette(X, km["label"])
    a, b, c, e = st.columns(4)
    a.metric("Jumlah cluster (K)", km["k"])
    b.metric("Silhouette rata-rata", istilah.angka(km["silhouette"]), istilah.tafsir_silhouette(km["silhouette"]),
             delta_color="off")
    c.metric("Inertia", istilah.angka(km["inertia"], 1))
    e.metric("Anggota bernilai negatif", int((nilai < 0).sum()))
    B.tampil_hasil(prep, km["label"], km["k"], "K-Means", "centroid")
    _penutup(prep)


def _penutup(prep):
    st.divider()
    B.cek_konsistensi(prep)
    ui.tombol_lanjut("Lanjut ke B. Agglomerative", ui.SUB_AGGLO)
