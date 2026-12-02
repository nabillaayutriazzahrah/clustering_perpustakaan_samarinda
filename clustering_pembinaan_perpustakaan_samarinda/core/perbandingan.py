"""Perbandingan data asli (database dari perpustakaan) dengan data olahan (Data Cluster Pembinaan).

Data asli dan data olahan berada dalam SATU file Excel (dua sheet). Data asli hanya dibaca untuk dibandingkan;
data olahan adalah data yang dibersihkan di Tahap 4 dan dipakai untuk clustering. Tidak ada data yang diubah.
"""
import difflib
import re

import numpy as np
import pandas as pd

from . import atribut as A

# kolom data olahan -> potongan nama kolom pada data asli (dicari tanpa membedakan huruf besar/kecil)
PETA_KOLOM = {
    "KATEGORI 1": "kategori 1",
    "KATEGORI 2": "kategori 2",
    "KECAMATAN": "kecamatan",
    "KELURAHAN": "kelurahan",
    "JUMLAH RUANGAN": "jumlah ruangan",
    "STATUS GEDUNG": "status gedung",
    "AKREDITASI PERPUSTAKAAN": "akreditasi perpustakaan",
    "KEPALA PERPUSTAKAAN": "kepala perpustakaan",
    "RATA-RATA KUNJUNGAN": "kunjungan",
}
KOLOM_ANGKA = {"JUMLAH RUANGAN", "RATA-RATA KUNJUNGAN"}
KOLOM_NAMA = "NAMA LEMBAGA"
AMBANG_MIRIP = 0.80          # kemiripan nama minimal agar dianggap lembaga yang sama (nama diperbaiki)

SAMA, DIISI, DIUBAH, DIKOSONGKAN = "Sama", "Diisi", "Diubah", "Dikosongkan"


# ------------------------------------------------------------------ membaca data asli
def cari_header(mentah, maks=30):
    """Nomor baris (mulai 0) yang berisi judul 'NAMA LEMBAGA', atau None."""
    for i in range(min(len(mentah), maks)):
        if mentah.iloc[i].astype(str).str.strip().str.upper().eq(KOLOM_NAMA).any():
            return i
    return None


def tampak_data_asli(mentah):
    """Sheet berbentuk database asli: ada judul 'NAMA LEMBAGA' dan kolomnya banyak (data olahan hanya ~11 kolom).

    Judul boleh di baris pertama (file Data_Cluster_Pembinaan) atau di bawah beberapa baris judul/catatan
    (file Database_Pendataan_Perpustakaan)."""
    h = cari_header(mentah)
    return h is not None and mentah.shape[1] >= 20


def _nama_kolom(atas, bawah):
    """Gabungkan dua baris judul (judul kelompok di atas, judul rinci di bawah) menjadi satu nama kolom."""
    nama, grup = [], None
    for i, (a, b) in enumerate(zip(atas, bawah)):
        ada_a, ada_b = pd.notna(a), pd.notna(b)
        a_, b_ = (str(a).strip() if ada_a else ""), (str(b).strip() if ada_b else "")
        if ada_a and ada_b:
            grup, n = a_, f"{a_} - {b_}"
        elif ada_a:
            grup, n = None, a_
        elif ada_b:
            n = f"{grup} - {b_}" if grup else b_
        else:
            n = f"Kolom {A.huruf_kolom(i)} (tanpa judul)"
        nama.append(n)
    unik, hitung = [], {}
    for n in nama:
        hitung[n] = hitung.get(n, 0) + 1
        unik.append(n if hitung[n] == 1 else f"{n} ({hitung[n]})")
    return unik


def baca_database_asli(mentah):
    """Sheet database asli (dibaca tanpa judul kolom) -> tabel dengan judul kolom yang rapi.

    Judul kolom bisa dua baris; baris kosong dan catatan di atas judul dilewati. Kolom `Baris_Excel` memuat
    nomor baris di Excel. Mengembalikan None jika judul 'NAMA LEMBAGA' tidak ditemukan.
    """
    h = cari_header(mentah)
    if h is None:
        return None
    kol_nama = int(np.flatnonzero(mentah.iloc[h].astype(str).str.strip().str.upper().eq(KOLOM_NAMA))[0])
    ada_sub = h + 1 < len(mentah) and pd.isna(mentah.iat[h + 1, kol_nama])
    bawah = mentah.iloc[h + 1] if ada_sub else pd.Series([np.nan] * mentah.shape[1])
    awal = h + (2 if ada_sub else 1)
    d = mentah.iloc[awal:].copy()
    d.columns = _nama_kolom(mentah.iloc[h].tolist(), bawah.tolist())
    d = d[d[d.columns[kol_nama]].notna()]
    d.insert(0, "Baris_Excel", d.index + 1)
    return d.reset_index(drop=True)


def _cari(df, potongan):
    pot = potongan.lower()
    sama = [c for c in df.columns if str(c).strip().lower() == pot]
    if sama:
        return sama[0]
    return next((c for c in df.columns if pot in str(c).lower()), None)


def kolom_asli(df_asli):
    """Kolom data olahan -> nama kolom yang sesuai di data asli (None jika tidak ada)."""
    hasil = {KOLOM_NAMA: _cari(df_asli, "nama lembaga")}
    for k, pot in PETA_KOLOM.items():
        hasil[k] = _cari(df_asli, pot)
    return hasil


# ------------------------------------------------------------------ nilai
def _angka(x):
    if pd.isna(x):
        return np.nan
    if isinstance(x, (int, float, np.integer, np.floating)):
        return float(x)
    m = re.search(r"[-+]?\d+(?:[.,]\d+)?", str(x))
    return float(m.group().replace(",", ".")) if m else np.nan


def _teks(x):
    if pd.isna(x):
        return ""
    t = re.sub(r"\s+", " ", str(x).strip())
    return "" if t.lower() in {"", "-", "--", "nan", "none"} else t


def _kunci_nama(x):
    return re.sub(r"\s+", " ", str(x).strip().lower())


def _tampil(x, angka):
    if angka:
        return "" if pd.isna(x) else f"{x:g}"
    return x


# ------------------------------------------------------------------ pencocokan lembaga
def cocokkan(asli, olahan, kol_a):
    """Cocokkan lembaga data asli dengan data olahan.

    Urutan: nama persis (tanpa membedakan huruf besar/kecil dan spasi), lalu nama yang mirip pada kecamatan yang
    sama (nama diperbaiki). Mengembalikan tabel pasangan (indeks asli, indeks olahan, cara cocok).
    """
    ka = asli[kol_a[KOLOM_NAMA]].map(_kunci_nama)
    ko = olahan[KOLOM_NAMA].map(_kunci_nama)
    peta_o = {}
    for i, k in ko.items():
        peta_o.setdefault(k, i)
    pasangan, sisa_a, terpakai = [], [], set()
    for i, k in ka.items():
        j = peta_o.get(k)
        if j is not None and j not in terpakai:
            pasangan.append((i, j, "Nama sama"))
            terpakai.add(j)
        else:
            sisa_a.append(i)
    sisa_o = [j for j in olahan.index if j not in terpakai]
    kec_a = kol_a.get("KECAMATAN")
    kandidat = []
    for i in sisa_a:
        for j in sisa_o:
            if kec_a and "KECAMATAN" in olahan.columns and \
                    _teks(asli.at[i, kec_a]).lower() != _teks(olahan.at[j, "KECAMATAN"]).lower():
                continue
            r = difflib.SequenceMatcher(None, ka[i], ko[j]).ratio()
            if r >= AMBANG_MIRIP:
                kandidat.append((r, i, j))
    dipakai_a, dipakai_o = set(), set()
    for r, i, j in sorted(kandidat, reverse=True):
        if i in dipakai_a or j in dipakai_o:
            continue
        pasangan.append((i, j, "Nama diperbaiki"))
        dipakai_a.add(i)
        dipakai_o.add(j)
    return pd.DataFrame(pasangan, columns=["i_asli", "i_olahan", "Cara cocok"])


# ------------------------------------------------------------------ perbandingan nilai
def _jenis(a, o, angka):
    if angka:
        ak, ok = pd.isna(a), pd.isna(o)
        sama = (ak and ok) or (not ak and not ok and abs(a - o) < 1e-9)
    else:
        ak, ok = a == "", o == ""
        sama = (ak and ok) or (not ak and not ok and a.lower() == o.lower())
    if sama:
        return SAMA
    if ak and not ok:
        return DIISI
    if ok and not ak:
        return DIKOSONGKAN
    return DIUBAH


def banding(asli, olahan, kol_a=None):
    """Bandingkan data asli dan data olahan.

    Hasil (dict):
      ringkas   : jumlah baris dan hasil pencocokan lembaga
      per_kolom : jumlah nilai Sama / Diisi / Diubah / Dikosongkan untuk tiap kolom
      perubahan : daftar seluruh nilai yang berbeda (satu baris per nilai)
      hanya_asli, hanya_olahan, nama_diperbaiki : daftar lembaga
      kolom_baru: kolom data olahan yang tidak ada di data asli
    """
    kol_a = kol_a or kolom_asli(asli)
    if kol_a.get(KOLOM_NAMA) is None or KOLOM_NAMA not in olahan.columns:
        raise ValueError("Kolom NAMA LEMBAGA tidak ditemukan pada salah satu data.")
    cocok = cocokkan(asli, olahan, kol_a)
    baris_excel_o = olahan.index + 2

    perubahan, per_kolom = [], []
    kolom_baru = [c for c in olahan.columns if c != KOLOM_NAMA and c not in PETA_KOLOM and not A.tanpa_judul(c)]
    for k, ka in [(k, kol_a.get(k)) for k in PETA_KOLOM]:
        if k not in olahan.columns:
            continue
        if ka is None:
            kolom_baru.append(k)
            continue
        angka = k in KOLOM_ANGKA
        hitung = {SAMA: 0, DIISI: 0, DIUBAH: 0, DIKOSONGKAN: 0}
        for _, r in cocok.iterrows():
            a, o = asli.at[r.i_asli, ka], olahan.at[r.i_olahan, k]
            a_, o_ = (_angka(a), _angka(o)) if angka else (_teks(a), _teks(o))
            j = _jenis(a_, o_, angka)
            hitung[j] += 1
            if j != SAMA:
                perubahan.append({
                    "Baris asli": int(asli.at[r.i_asli, "Baris_Excel"]),
                    "Baris olahan": int(baris_excel_o[olahan.index.get_loc(r.i_olahan)]),
                    "Nama lembaga": olahan.at[r.i_olahan, KOLOM_NAMA], "Kolom": k,
                    "Nilai asli": "" if (angka and pd.isna(a_)) or (not angka and a_ == "") else
                    (str(a).strip() if not pd.isna(a) else ""),
                    "Nilai olahan": "" if (angka and pd.isna(o_)) or (not angka and o_ == "") else
                    (str(o).strip() if not pd.isna(o) else ""),
                    "Jenis perubahan": j})
        total = sum(hitung.values())
        per_kolom.append({"Kolom": k, **hitung, "Total dicek": total,
                          "Berbeda": total - hitung[SAMA],
                          "Persen berbeda": (total - hitung[SAMA]) / max(total, 1) * 100})
    perubahan = pd.DataFrame(perubahan, columns=["Baris asli", "Baris olahan", "Nama lembaga", "Kolom", "Nilai asli",
                                                 "Nilai olahan", "Jenis perubahan"])

    ada_a, ada_o = set(cocok["i_asli"]), set(cocok["i_olahan"])
    hanya_asli = asli.loc[[i for i in asli.index if i not in ada_a]]
    hanya_asli = pd.DataFrame({
        "Baris asli": hanya_asli["Baris_Excel"].astype(int).values,
        "Nama lembaga": hanya_asli[kol_a[KOLOM_NAMA]].values,
        "Kecamatan": hanya_asli[kol_a["KECAMATAN"]].values if kol_a.get("KECAMATAN") else ""})
    hanya_olahan = olahan.loc[[j for j in olahan.index if j not in ada_o]]
    hanya_olahan = pd.DataFrame({
        "Baris olahan": (hanya_olahan.index + 2).astype(int),
        "Nama lembaga": hanya_olahan[KOLOM_NAMA].values,
        "Kecamatan": hanya_olahan["KECAMATAN"].values if "KECAMATAN" in hanya_olahan else ""})
    diperbaiki = cocok[cocok["Cara cocok"] == "Nama diperbaiki"]
    nama_diperbaiki = pd.DataFrame({
        "Baris asli": [int(asli.at[i, "Baris_Excel"]) for i in diperbaiki.i_asli],
        "Nama di data asli": [asli.at[i, kol_a[KOLOM_NAMA]] for i in diperbaiki.i_asli],
        "Nama di data olahan": [olahan.at[j, KOLOM_NAMA] for j in diperbaiki.i_olahan]})

    ringkas = {"baris_asli": len(asli), "baris_olahan": len(olahan), "cocok_sama": int((cocok["Cara cocok"] == "Nama sama").sum()),
               "cocok_diperbaiki": len(diperbaiki), "hanya_asli": len(hanya_asli), "hanya_olahan": len(hanya_olahan),
               "kolom_asli": asli.shape[1] - 1, "kolom_olahan": olahan.shape[1]}
    return {"ringkas": ringkas, "per_kolom": pd.DataFrame(per_kolom), "perubahan": perubahan,
            "hanya_asli": hanya_asli, "hanya_olahan": hanya_olahan, "nama_diperbaiki": nama_diperbaiki,
            "kolom_baru": kolom_baru, "kolom_asli": kol_a}
