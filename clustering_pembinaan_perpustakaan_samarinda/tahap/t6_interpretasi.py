"""Tahap 6 - Interpretation of Results: perbandingan K-Means dan Agglomerative, ciri cluster, kesimpulan, unduhan.

Ensemble (penggabungan hasil) sengaja tidak dipakai karena cara penggabungan sebelumnya tidak memiliki
dasar metodologis yang kuat dan sulit dijelaskan. Sebagai gantinya kedua metode dibandingkan secara terbuka, lalu
satu metode dipilih sebagai acuan status dengan aturan yang tertulis.
"""
import numpy as np
import pandas as pd
import streamlit as st

from core import clustering as C
from core import hasil as H
from core import istilah
from core import ui

METODE = ["K-Means", "Agglomerative"]


def _acuan_bawaan(info, sig):
    """Metode acuan bawaan; dihitung ulang jika hasil clustering berubah."""
    acuan, alasan = C.pilih_acuan(info)
    if st.session_state.get("_acuan_sig") != sig:
        st.session_state["_acuan_sig"] = sig
        st.session_state["p_acuan"] = acuan
    return acuan, alasan


def _interpretasi_metode(prep, hasil, label, kolom, nama, k):
    """Interpretasi satu metode: jumlah anggota, pola kondisi (satuan asli), ciri cluster, dan arti status."""
    status = C.nama_status(k)
    X = prep["X"]
    nilai = C.nilai_silhouette(X, label)
    c_asli, c_std = C.hitung_centroid(prep["fitur"], prep["Z"], label, prep["nama_fitur"])
    a, b, c = st.columns(3)
    a.metric("Jumlah cluster (K)", k)
    b.metric(f"Silhouette {nama}", istilah.angka(nilai.mean()), istilah.tafsir_silhouette(nilai.mean()),
             delta_color="off")
    c.metric("Anggota bernilai negatif", int((nilai < 0).sum()))
    ui.catatan(istilah.ringkasan_kalimat(hasil, k, status, kolom, awalan=f"{nama}. "))

    st.markdown("##### Jumlah anggota dan pola kondisi tiap cluster")
    pola = istilah.pola_cluster(prep["baris"], label, k, status)
    ui.tabel_rapi(pola.drop(columns=["Komposisi"], errors="ignore"), desimal={"Cluster": 0, "Jumlah anggota": 0, "Median ruangan": 1,
                                 "Median kunjungan": 1, "Gedung negara": 0,
                                 "Perpustakaan terakreditasi": 0, "Non-sekolah": 0},
                  persen=["Persen", "Gedung negara", "Perpustakaan terakreditasi"])
    for kalimat in istilah.kalimat_pola(pola):
        st.markdown(f"- {kalimat}")
    if "Non-sekolah" in pola.columns and pola["Non-sekolah"].sum():
        r = pola.loc[pola["Non-sekolah"].idxmax()]
        st.caption(f"Catatan: {int(r['Non-sekolah'])} dari {int(pola['Non-sekolah'].sum())} lembaga non-sekolah berada "
                   f"di Cluster {r['Cluster']}. Akreditasi sekolah tidak berlaku bagi lembaga non-sekolah (kodenya 0), "
                   "jadi nilai akreditasi sekolah yang rendah di cluster ini sebagian karena jenis lembaganya.")

    st.markdown("##### Ciri tiap cluster dibanding rata-rata seluruh lembaga")
    ui.grafik_centroid(c_std, prep["nama_fitur"], ui.teks_cluster(range(1, k + 1), status),
                       f"Nilai terstandarisasi pusat cluster {nama} (0 = rata-rata seluruh lembaga)")
    st.caption("Batang biru = di atas rata-rata, oranye = di bawah rata-rata. Satuannya simpangan baku.")
    ui.arti_status(hasil, c_std, k, prep["nama_fitur"], kolom)
    st.markdown("##### " + ("Centroid K-Means" if nama == "K-Means" else "Pusat cluster Agglomerative") + " (tabel)")
    st.write("**Satuan asli:**")
    ui.tabel_rapi(c_asli, desimal={c: 3 for c in prep["nama_fitur"]} | {"Cluster": 0, "Jumlah_Anggota": 0})
    st.write("**Terstandarisasi:**")
    ui.tabel_rapi(c_std, desimal={c: 2 for c in prep["nama_fitur"]} | {"Cluster": 0, "Jumlah_Anggota": 0})
    st.caption("Atribut berawalan LOG_ berupa logaritma natural dari (1 + nilai). Untuk kembali ke angka "
               "sebenarnya, hitung e^nilai - 1. " + istilah.KET_RATA_BINER)


def _grafik_wilayah(hasil, kol_wilayah, k, status):
    t = pd.crosstab(hasil[kol_wilayah], hasil[H.KOLOM_AKHIR]).reindex(columns=range(1, k + 1), fill_value=0)
    t.columns = ui.teks_cluster(t.columns, status)
    panjang = t.reset_index().melt(id_vars=kol_wilayah, var_name="Cluster", value_name="Jumlah")
    ui.grafik_wilayah(panjang, kol_wilayah, ui.teks_cluster(range(1, k + 1), status))


def render():
    ui.judul("6. Interpretation of Results",
             "Tahap ini membandingkan hasil K-Means dan Agglomerative, menjelaskan ciri setiap cluster, lalu menarik "
             "kesimpulan. Semua angka di sini dihitung langsung dari hasil Tahap 5.")
    data = ui.prasyarat("data", "Data belum dimuat.", "2. Data Acquisition")
    prep = ui.prasyarat("prep", "Data belum disiapkan.", "4. Data Preparation")
    km = ui.prasyarat("km_hasil", "K-Means belum dijalankan. Jalankan pada Tahap 5, submenu A. K-Means.",
                      ui.SUB_KMEANS)
    ag = ui.prasyarat("ag_hasil", "Agglomerative belum dijalankan. Jalankan pada Tahap 5, submenu B. Agglomerative.",
                      ui.SUB_AGGLO)
    if not (km["sidik"] == ag["sidik"] == prep["sidik"]):
        ui.catatan("Hasil K-Means atau Agglomerative dibuat dari data yang berbeda dengan data siap saat ini. "
                   "Jalankan ulang kedua metode di Tahap 5.", "peringatan")
        ui.tombol_lanjut("Kembali ke Tahap 5: A. K-Means", ui.SUB_KMEANS)
        st.stop()

    kl = ui.ambil_klaster()
    k_km, k_ag = kl["k_km"], kl["k_ag"]
    X = prep["X"]
    banding, info = C.banding_metode(X, kl["km"], kl["agglo"])
    sig = (prep["sidik"], k_km, k_ag, hash(np.asarray(kl["km"]).tobytes()), hash(np.asarray(kl["agglo"]).tobytes()))
    acuan_rule, alasan_rule = C.pilih_acuan(info)
    if st.session_state.get("_acuan_sig") != sig:      # hasil baru -> kembali ke hasil aturan
        st.session_state["p_acuan"] = acuan_rule
        st.session_state["_acuan_sig"] = sig

    a, b, c, d = st.columns(4)
    a.metric("Lembaga yang dikelompokkan", ui.angka_id(len(X)))
    b.metric("Jumlah cluster K-Means / Agglo", f"{k_km} / {k_ag}")
    c.metric("Silhouette K-Means / Agglo", f"{istilah.angka(info['sil_km'])} / {istilah.angka(info['sil_ag'])}")
    if info["sama_k"]:
        d.metric("Nomor cluster sama di kedua metode", f"{istilah.angka(info['sama_persen'], 1)}%")
    else:
        d.metric("Kemiripan hasil (ARI)", istilah.angka(info["ari"]))

    nama_tab = ["Perbandingan metode", "Interpretasi K-Means", "Interpretasi Agglomerative",
                "Karakteristik dan anggota", "Visualisasi", "Kesimpulan", "Unduh"]
    ui.petunjuk_tab(nama_tab)
    t_bd, t_km, t_ag, t_kar, t_viz, t_kes, t_unduh = st.tabs(ui.label_tab(nama_tab))

    # ------------------------------------------------------------ perbandingan
    with t_bd:
        st.write("**Proses:** kedua metode memakai data, atribut, dan normalisasi yang sama. Jumlah cluster (K) "
                 "dipilih dari evaluasi masing-masing metode, sehingga boleh berbeda"
                 + (" (pada hasil ini sama)." if info["sama_k"] else f" (K-Means {k_km}, Agglomerative {k_ag}).")
                 + " Hasil kedua metode **tidak digabung**; masing-masing dinilai apa adanya, lalu dibandingkan.")
        ui.tabel_rapi(banding.assign(**{m: banding[m].map(lambda v: istilah.angka(v) if isinstance(v, float)
                                                           else str(v)) for m in METODE}))
        kiri, kanan = st.columns(2)
        with kiri:
            ui.grafik_metrik(pd.DataFrame({"Metode": METODE, "Nilai": [info["sil_km"], info["sil_ag"]]}),
                             "Silhouette rata-rata tiap metode")
        with kanan:
            ui.grafik_banding_sebaran(kl["km"], kl["agglo"])
        st.markdown("##### Kesamaan hasil kedua metode")
        silang = C.tabel_silang(kl["km"], kl["agglo"])
        silang.index = [f"K-Means {i}" for i in silang.index]
        silang.columns = [f"Agglo {c}" for c in silang.columns]
        ui.tabel_rapi(silang.reset_index().rename(columns={"index": "Cluster"}), desimal=0)
        if info["sama_k"]:
            st.write(f"Angka pada diagonal adalah lembaga yang masuk nomor cluster sama di kedua metode: "
                     f"**{int((np.asarray(kl['km']) == np.asarray(kl['agglo'])).sum())} dari {len(X)} lembaga "
                     f"({istilah.angka(info['sama_persen'], 1)}%)**. Adjusted Rand Index = "
                     f"**{istilah.angka(info['ari'])}** (1 = identik, 0 = seperti acak). Nomor cluster bisa "
                     "dibandingkan karena di kedua metode nomor diurutkan dengan cara yang sama (1 = rata-rata "
                     "atribut terendah).")
        else:
            st.write(f"K kedua metode berbeda (K-Means {k_km}, Agglomerative {k_ag}), sehingga nomor cluster tidak "
                     "dibandingkan satu per satu. Tabel di atas menunjukkan sebaran lembaga K-Means ke cluster "
                     f"Agglomerative. Adjusted Rand Index = **{istilah.angka(info['ari'])}** (1 = identik, 0 = "
                     "seperti acak).")

        st.markdown("##### Metode acuan untuk status lembaga")
        ui.catatan("**Aturan pemilihan:** (1) pilih metode yang lebih sedikit melanggar syarat sebaran (cluster di bawah "
                   f"{C.BATAS_KECIL:.0f}% atau di atas {C.BATAS_DOMINAN:.0f}% data); (2) jika sama dan K sama, pilih "
                   "Silhouette lebih tinggi (selisih 0,02 atau lebih), lalu anggota negatif lebih sedikit; (3) jika "
                   "masih sama atau K berbeda, pilih K-Means karena memiliki centroid.\n"
                   f"**Hasil aturan: {acuan_rule}.** {alasan_rule}")
        acuan = st.radio("Metode acuan yang dipakai pada tab berikutnya dan berkas unduhan", METODE, key="p_acuan",
                         horizontal=True)
        if acuan != acuan_rule:
            st.caption("Anda memilih metode yang berbeda dari hasil aturan. Alasannya perlu dicatat dalam laporan.")
        st.caption("Hasil kedua metode tidak digabung (ensemble): penelitian ini membandingkan K-Means dan "
                   "Agglomerative pada data yang sama. Kolom Cluster_Akhir berisi cluster dari metode acuan, bukan "
                   "hasil gabungan.")

    alasan_acuan = alasan_rule if acuan == acuan_rule else f"Dipilih pengguna (hasil aturan: {acuan_rule})."
    hasil = H.susun_hasil(prep, kl, acuan)
    label = H.label_acuan(kl, acuan)
    k = H.k_acuan(kl, acuan)          # K metode acuan: dasar status, pola, wilayah, dan peta
    status = C.nama_status(k)
    kol_wilayah = prep.get("kol_wilayah")

    with t_km:
        _interpretasi_metode(prep, hasil, kl["km"], "Cluster_KMeans", "K-Means", k_km)
    with t_ag:
        _interpretasi_metode(prep, hasil, kl["agglo"], "Cluster_Agglomerative", "Agglomerative", k_ag)

    # ------------------------------------------------------------ karakteristik dan anggota
    with t_kar:
        st.write(f"Tabel berikut memakai **{acuan}** sebagai acuan status. Kolom Cluster_Akhir dan Status berisi "
                 f"cluster dari {acuan} (bukan gabungan kedua metode); kolom Kesesuaian_Metode menunjukkan apakah "
                 "kedua metode menempatkan lembaga itu di nomor cluster yang sama.")
        k1, k2 = st.columns([2, 1])
        semua_status = [status[i] for i in range(1, k + 1)]
        ui.jaga_pilihan("p_filter_status", semua_status, semua_status, banyak=True)
        pilih_status = k1.multiselect("Filter status", semua_status, key="p_filter_status")
        ui.awal("p_cari", "")
        cari = k2.text_input("Cari nama lembaga", key="p_cari")
        tampil = hasil[hasil["Status"].isin(pilih_status)]
        if cari.strip():
            tampil = tampil[tampil["Nama"].str.contains(cari.strip(), case=False, na=False, regex=False)]
        st.caption(f"{len(tampil)} dari {len(hasil)} lembaga ditampilkan.")
        ui.tabel(tampil, tinggi=420)
        if info["sama_k"]:
            beda = hasil[hasil["Kesesuaian_Metode"] != "Sama di kedua metode"]
            st.markdown(f"**Lembaga yang berbeda cluster antar metode ({len(beda)})**")
            ui.tabel(beda[["ID_Baris_Asli", "Nama", "Cluster_KMeans", "Status_KMeans", "Cluster_Agglomerative",
                           "Status_Agglomerative", "Silhouette_Anggota"]], tinggi=320)
            st.caption("Lembaga ini umumnya berada di perbatasan dua cluster, sehingga statusnya perlu dicek langsung.")
        else:
            st.caption(f"K kedua metode berbeda ({k_km} dan {k_ag}), jadi perbedaan cluster per lembaga tidak "
                       "dihitung. Kolom Cluster_KMeans dan Cluster_Agglomerative tetap tersedia pada tabel di atas.")

    # ------------------------------------------------------------ visualisasi
    with t_viz:
        ui.jaga_pilihan("p_viz", acuan, METODE)
        sumber = st.radio("Hasil yang ditampilkan", METODE, key="p_viz", horizontal=True)
        lab = kl["km"] if sumber == "K-Means" else kl["agglo"]
        k_s = k_km if sumber == "K-Means" else k_ag
        status_s = C.nama_status(k_s)
        urut = ui.teks_cluster(range(1, k_s + 1), status_s)
        teks = ui.teks_cluster(lab, status_s)
        kiri, kanan = st.columns(2)
        with kiri:
            ui.grafik_jumlah(teks, urut, f"Jumlah anggota tiap cluster ({sumber})")
        with kanan:
            ui.grafik_silhouette_plot(C.nilai_silhouette(X, lab), lab, f"Silhouette plot {sumber} (K = {k_s})", status_s)
        pca = ui.koordinat_pca(prep)
        ui.grafik_sebaran(pca, teks, urut, prep["info"]["Nama"], "centroid" if sumber == "K-Means" else "rata-rata",
                          f"Sebaran hasil {sumber} (PCA 2 dimensi)")
        st.caption(istilah.KET_CENTROID.replace("**", ""))
        if kol_wilayah:
            st.markdown(f"**Komposisi cluster acuan ({acuan}) per {kol_wilayah.lower()}**")
            _grafik_wilayah(hasil, kol_wilayah, k, status)
        if "Latitude" in hasil.columns and hasil["Latitude"].notna().any():
            tersedia = hasil[hasil["Latitude"].notna() & hasil["Longitude"].notna()]
            st.markdown(f"**Peta lokasi (cluster acuan: {acuan})**")
            st.caption(f"{len(tersedia)} dari {len(hasil)} lembaga memiliki koordinat.")
            ui.peta(tersedia, ui.teks_cluster(tersedia[H.KOLOM_AKHIR], status),
                    ui.teks_cluster(range(1, k + 1), status))

    # ------------------------------------------------------------ kesimpulan
    with t_kes:
        n_awal, n_akhir = prep["n_awal"], len(X)
        alasan_hapus = (prep["dibuang"]["Alasan_Dihapus"].value_counts() if len(prep["dibuang"]) else pd.Series(dtype=int))
        pola = istilah.pola_cluster(prep["baris"], label, k, status)
        rk, ra = km["rek"], ag["rek"]
        butir = [
            f"**Data:** dari {n_awal} baris data lembaga, {n_awal - n_akhir} baris dihapus"
            + (" (" + "; ".join(f"{a.lower()}: {b}" for a, b in alasan_hapus.items()) + ")" if len(alasan_hapus) else "")
            + f", sehingga {n_akhir} lembaga dikelompokkan dengan {len(prep['nama_fitur'])} atribut.",
            f"**Jumlah cluster:** K-Means (titik siku Elbow K = {rk['acuan']}) merekomendasikan K = {rk['rekomendasi']}, "
            f"dan Agglomerative (lonjakan jarak penggabungan K = {ra['acuan']}) merekomendasikan K = {ra['rekomendasi']}. "
            f"K yang dipakai: K-Means **{k_km}**, Agglomerative **{k_ag}**.",
            f"**Kualitas pengelompokan:** Silhouette K-Means {istilah.angka(info['sil_km'])} dan Agglomerative "
            f"{istilah.angka(info['sil_ag'])}; keduanya tergolong {istilah.tafsir_silhouette(min(info['sil_km'], info['sil_ag']))}"
            " menurut pedoman umum. Artinya ada pola yang nyata, tetapi batas antar cluster tidak tegas; lembaga di "
            "perbatasan bisa masuk cluster tetangga.",
            f"**Sebaran anggota:** K-Means cluster terkecil {istilah.angka(info['pk_km'], 1)}% dan terbesar "
            f"{istilah.angka(info['pb_km'], 1)}%; Agglomerative terkecil {istilah.angka(info['pk_ag'], 1)}% dan "
            f"terbesar {istilah.angka(info['pb_ag'], 1)}%.",
            (f"**Kesamaan:** kedua metode menempatkan {istilah.angka(info['sama_persen'], 1)}% lembaga di nomor "
             f"cluster yang sama (ARI {istilah.angka(info['ari'])}), jadi pola utamanya konsisten."
             if info["sama_k"] else
             f"**Kesamaan:** K berbeda, sehingga hanya ARI yang dihitung: {istilah.angka(info['ari'])} "
             "(1 = identik, 0 = seperti acak)."),
            f"**Metode acuan:** {acuan}. {alasan_acuan}",
        ]
        for b_ in butir:
            st.markdown(f"- {b_}")
        st.markdown(f"##### Pola kondisi tiap cluster ({acuan})")
        for kalimat in istilah.kalimat_pola(pola):
            st.markdown(f"- {kalimat}")
        c_std_acuan = C.hitung_centroid(prep["fitur"], prep["Z"], label, prep["nama_fitur"])[1]
        ui.arti_status(hasil, c_std_acuan, k, prep["nama_fitur"], H.KOLOM_AKHIR)
        wilayah = H.ringkasan_wilayah(hasil, kol_wilayah, k)
        if wilayah is not None:
            st.markdown(f"**Jumlah lembaga tiap status per {kol_wilayah.lower()}**")
            ui.tabel_rapi(wilayah, desimal=0)
        st.markdown("##### Keterbatasan")
        st.markdown(
            "- Status bersifat relatif (membandingkan lembaga satu dengan yang lain), bukan standar resmi.\n"
            "- Akreditasi sekolah tidak berlaku untuk lembaga non-sekolah (kodenya 0), sehingga lembaga non-sekolah "
            "cenderung berada di cluster dengan nilai rendah.\n"
            "- Nilai kunjungan dan ruangan yang sangat besar dibatasi di persentil 95 pada Tahap 4; beberapa "
            "nilai kemungkinan salah ketik dan perlu dikonfirmasi ke Dinas.\n"
            "- Satuan periode rata-rata kunjungan tidak tercantum di data sumber.")

    # ------------------------------------------------------------ unduh
    with t_unduh:
        st.write(f"Berkas dibuat dari hasil terakhir dengan **{acuan}** sebagai acuan status. Excel berisi hasil akhir, "
                 "arti status, pola cluster, perbandingan metode, tabel silang, silhouette per cluster, centroid "
                 "K-Means, pusat Agglomerative, pemilihan K, parameter, jejak persiapan, data yang dihapus, dan kamus.")
        tabel_km, _ = ui.hitung_sapu_kmeans(X, km["k_maks"], km["n_init"], km["seed"])
        tabel_ag, _ = ui.hitung_sapu_agglo(X, ag["k_maks"], ag["linkage"])
        pilih_ag = C.jarak_penggabungan(ui.hitung_pohon(X, ag["linkage"]), ag["k_maks"]).merge(tabel_ag, on="K",
                                                                                                 how="outer")
        tambahan = {"PILIH_K_KMEANS": tabel_km, "PILIH_K_AGGLO": pilih_ag}
        with st.spinner("Menyiapkan berkas..."):
            excel = H.buat_excel(data, prep, kl, acuan, banding, kol_wilayah, tambahan, alasan_acuan)
        st.download_button("Unduh Excel lengkap (.xlsx)", excel, file_name="hasil_clustering_lengkap.xlsx",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", type="primary")
        km_asli = H.tabel_centroid(prep, kl["km"], k_km)[0]
        c1, c2, c3 = st.columns(3)
        c1.download_button("CSV hasil akhir", H.ke_csv(hasil), file_name="hasil_clustering_akhir.csv", mime="text/csv")
        c2.download_button("CSV centroid K-Means", H.ke_csv(km_asli), file_name="centroid_kmeans.csv", mime="text/csv")
        c3.download_button("CSV pola cluster", H.ke_csv(pola), file_name="pola_cluster.csv", mime="text/csv")
        st.caption("Catatan untuk tim website: gunakan kolom Cluster_Akhir dan Status pada HASIL_AKHIR. Penjelasan "
                   "setiap kolom ada pada sheet KAMUS_KOLOM.")
