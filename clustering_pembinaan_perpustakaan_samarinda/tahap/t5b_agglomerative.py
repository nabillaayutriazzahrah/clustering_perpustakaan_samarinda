"""Tahap 5, submenu B - Data Clustering: Agglomerative (halaman tersendiri, terpisah dari K-Means).

Alurnya sama dengan submenu A agar evaluasi kedua metode mudah dibandingkan. Perbedaannya: Elbow diganti
dendrogram dan jarak penggabungan, karena Agglomerative tidak punya centroid.
"""
import streamlit as st

from core import clustering as C
from core import istilah
from core import penjelasan as J
from core import ui
from tahap import t5_bersama as B


def _evaluasi(X, k_maks):
    pohon = ui.hitung_pohon(X, C.LINKAGE)
    sil, label_k = ui.hitung_sapu_agglo(X, k_maks, C.LINKAGE)
    jarak = C.jarak_penggabungan(pohon, k_maks)
    k_lonjak, tabel_lonjak = C.k_lonjakan(jarak)
    rek = C.rekomendasi_k(sil, k_lonjak)
    return pohon, sil, label_k, jarak, k_lonjak, tabel_lonjak, rek


def _catatan_beda_k(sil, rek):
    """Bila K-Means sudah dijalankan: jelaskan K kedua metode memakai angka Agglomerative sendiri."""
    km = st.session_state.get("km_hasil")
    ag = st.session_state.get("ag_hasil")
    if not km or not ag:
        return
    if km["k"] == ag["k"]:
        ui.catatan(f"K-Means dan Agglomerative sama-sama memakai **K = {ag['k']}**.")
        return
    teks = (f"K-Means memakai K = {km['k']}, Agglomerative K = {ag['k']}. Data, atribut, dan normalisasi sama; K "
            "dipilih dari evaluasi masing-masing metode dan tidak dipaksakan sama.")
    baris = sil[sil["K"] == km["k"]]
    if len(baris):
        r = baris.iloc[0]
        teks += (f" Pada Agglomerative, K = {km['k']} menghasilkan cluster terkecil {int(r['Anggota terkecil'])} anggota "
                 f"({istilah.angka(r['Persen terkecil'], 1)}%) dan terbesar {int(r['Anggota terbesar'])} anggota "
                 f"({istilah.angka(r['Persen terbesar'], 1)}%).")
    ui.catatan(teks)


def render():
    ui.judul(ui.H_AGGLO,
             "Data dikelompokkan dengan Agglomerative memakai data hasil Tahap 4 yang sama dengan K-Means. Nomor "
             "cluster diurutkan: 1 = nilai atribut rata-rata terendah.")
    prep = B.ambil_prep()
    X = prep["X"]
    k_maks = min(C.K_MAKS, len(X) - 1)
    B.data_dan_parameter(prep, k_maks)

    ui.langkah("1", "Penjelasan metode Agglomerative Clustering")
    ui.kartu_penjelasan(J.AGGLO)

    ui.langkah("2", "Alur evaluasi dan pemilihan K", "Lima langkah yang akan ditampilkan setelah tombol ditekan.")
    ui.tabel_alur(J.ALUR_AGGLO)

    ui.langkah("3", "Jalankan Agglomerative",
               "Tombol ini menjalankan evaluasi K dan Agglomerative. Hasil tersimpan sampai data diubah.")
    mode, k_manual = B.kontrol_k("p_mode_ag", "p_k_ag", "Agglomerative")
    if st.button("Jalankan Agglomerative", type="primary"):
        with st.spinner("Menghitung dendrogram, Silhouette, dan menjalankan Agglomerative..."):
            _, _, _, _, _, _, rek = _evaluasi(X, k_maks)
            k = rek["rekomendasi"] if mode == "auto" else int(k_manual)
            label = C.jalankan_agglomerative(X, k, C.LINKAGE)
            ui.hapus_hasil_mulai_dari("ag_hasil")
            st.session_state["ag_hasil"] = {"k": k, "mode": mode, "label": label, "linkage": C.LINKAGE,
                                           "k_maks": k_maks, "silhouette": C.evaluasi(X, label)["Silhouette"],
                                           "sidik": prep["sidik"], "rek": rek}

    ag = st.session_state.get("ag_hasil")
    if not ag:
        st.info("Belum ada hasil. Klik **Jalankan Agglomerative** untuk menampilkan evaluasi dan hasil clustering.")
        _penutup(prep)
        return

    pohon, sil, label_k, jarak, k_lonjak, tabel_lonjak, rek = _evaluasi(X, k_maks)
    st.success(f"Agglomerative dijalankan dengan K = {ag['k']} (linkage {ag['linkage']}; "
               f"{'rekomendasi evaluasi' if ag['mode'] == 'auto' else 'dipilih sendiri'}).")

    # ---------------------------------------------------------------- evaluasi
    ui.langkah("4", "Dendrogram dan jarak penggabungan",
               "Urutan penggabungan kelompok dan jarak setiap penggabungan.")
    icoord, dcoord, ivl = C.data_dendrogram(pohon, p=min(30, len(X)))
    ui.grafik_dendrogram(icoord, dcoord, ivl, C.ambang_potong(pohon, ag["k"]), ag["k"])
    st.caption(f"Cara membaca: makin tinggi garis, makin berbeda dua kelompok yang digabung. Garis putus-putus "
               f"memotong pohon menjadi {ag['k']} kelompok (K yang dijalankan). Pohon diringkas menjadi 30 kelompok "
               "terakhir.")
    ui.grafik_jarak_penggabungan(jarak, rek)
    t = tabel_lonjak[["K", "Jarak_Penggabungan", "Lonjakan"]].copy()
    t["Keterangan"] = ["Lonjakan terbesar" if k == rek["acuan"] else "" for k in t["K"]]
    ui.tabel_rapi(t, desimal={"K": 0, "Jarak_Penggabungan": 3, "Lonjakan": 3},
                  sorot=list(t["K"] == rek["acuan"]), pendek=["K"])
    st.caption("Jarak_Penggabungan K = biaya menggabung K kelompok menjadi K-1. Lonjakan K = Jarak K dikurangi Jarak "
               "K+1.")

    ui.langkah("5", "Penentuan kandidat K", "Lonjakan jarak terbesar ditambah satu K di kiri dan kanannya.")
    h = dict(zip(jarak["K"], jarak["Jarak_Penggabungan"]))
    if k_lonjak + 1 in h:
        ui.catatan(f"Lonjakan terbesar ada pada **K = {k_lonjak}**: menggabung {k_lonjak} kelompok menjadi "
                   f"{k_lonjak - 1} butuh jarak {istilah.angka(h[k_lonjak], 2)}, sedangkan {k_lonjak + 1} menjadi "
                   f"{k_lonjak} hanya {istilah.angka(h[k_lonjak + 1], 2)}. Kandidat: "
                   f"**K = {', '.join(map(str, rek['kandidat']))}**.")
    B.tabel_kandidat_ringkas(jarak, rek, False)

    ui.langkah("6", "Pemeriksaan jumlah anggota dan sebaran cluster",
               "Batang = persen anggota tiap cluster. Garis putus-putus = batas 5% dan 40%.")
    B.pemeriksaan_sebaran(prep, sil, label_k, rek, "Agglomerative", "rata-rata")

    ui.langkah("7", "Silhouette Plot dan Silhouette Score",
               "Batang ke kanan = cocok dengan clusternya; ke kiri (negatif) = lebih mirip cluster lain.")
    B.pemeriksaan_silhouette(prep, sil, label_k, rek, "Agglomerative")

    ui.langkah("8", "Penentuan K terbaik", "Gabungan jarak penggabungan, sebaran anggota, dan Silhouette.")
    B.penentuan_k(sil, rek, ag["k"], False, "Lonjakan jarak penggabungan")
    _catatan_beda_k(sil, rek)

    # ---------------------------------------------------------------- hasil
    ui.langkah("9", "Hasil Agglomerative", f"Hasil clustering dengan K = {ag['k']}.")
    nilai = C.nilai_silhouette(X, ag["label"])
    a, b, c, e = st.columns(4)
    a.metric("Jumlah cluster (K)", ag["k"])
    b.metric("Silhouette rata-rata", istilah.angka(ag["silhouette"]), istilah.tafsir_silhouette(ag["silhouette"]),
             delta_color="off")
    c.metric("Jumlah kuadrat dalam cluster", istilah.angka(C.jumlah_kuadrat_dalam(X, ag["label"]), 1))
    e.metric("Anggota bernilai negatif", int((nilai < 0).sum()))
    B.tampil_hasil(prep, ag["label"], ag["k"], "Agglomerative", "rata-rata")
    _penutup(prep)


def _penutup(prep):
    st.divider()
    B.cek_konsistensi(prep)
    if st.session_state.get("km_hasil") and st.session_state.get("ag_hasil"):
        ui.tombol_lanjut("Lanjut ke Tahap 6: Interpretation of Results", "6. Interpretation of Results")
    else:
        st.caption("Jalankan K-Means (submenu A) dan Agglomerative (submenu B) untuk lanjut ke Tahap 6.")
        ui.tombol_lanjut("Kembali ke A. K-Means", ui.SUB_KMEANS)
