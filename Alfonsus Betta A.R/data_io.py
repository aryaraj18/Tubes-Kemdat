"""
==========================================================================
 Alfonsus Betta A.R  --  Preprocessing (muat data, peran kolom, split, profil)
==========================================================================
 Kontrak untuk anggota lain:
   ctx = siapkan()  ->  objek Ctx berisi:
       ctx.df, ctx.kerja (tanpa kolom D), ctx.train, ctx.holdout,
       ctx.NUM, ctx.KAT, ctx.meta (metadata SDV atau None), ctx.waktu (dict detik latih)
   samakan_tipe(s, ref)  -> merapikan tipe data sintetis (dipakai semua generator)
 PENTING: tidak ada baris yang dihapus atau diubah secara manual (canary dilarang dihapus, KAK bagian 6).
"""
import os
from dataclasses import dataclass, field
import numpy as np
import pandas as pd
import config as cfg


@dataclass
class Ctx:
    df: pd.DataFrame
    kerja: pd.DataFrame
    train: pd.DataFrame
    holdout: pd.DataFrame
    NUM: list
    KAT: list
    meta: object = None
    rng: object = None
    waktu: dict = field(default_factory=dict)


def _cari_contoh():
    for p in [cfg.BASE / "data_contoh" / f"contoh_{cfg.DOMAIN}.csv",
              cfg.BASE / "notebooks" / "data_contoh" / f"contoh_{cfg.DOMAIN}.csv"]:
        if p.exists():
            return p
    raise FileNotFoundError("contoh_hr.csv tidak ditemukan di data_contoh/")


def muat_data():
    """SUMBER=contoh -> CSV latihan. SUMBER=asli -> PostgreSQL zona asli lewat fungsi terenkripsi + berlog."""
    if cfg.SUMBER == "contoh":
        return pd.read_csv(_cari_contoh(), dtype={c: str for c in cfg.ID_KOLOM})
    import psycopg2
    con = psycopg2.connect(host=os.environ["PG_HOST"], dbname=os.environ["PG_DB"],
                           user="analis", password=os.environ["PG_ANALIS_PASSWORD"])
    try:
        with con.cursor() as cur:
            # Fungsi ini mendekripsi dan MENCATAT pembacaan ke asli.log_akses (lihat infra/01_setup_enkripsi_log.sql)
            cur.execute("SELECT asli.baca_data_asli(%s)", (os.environ["KUNCI_DATA"],))
            baris = [r[0] for r in cur.fetchall()]
        con.commit()
    finally:
        con.close()
    df = pd.DataFrame(baris)[cfg.KOLOM]
    for c in cfg.ID_KOLOM:
        df[c] = df[c].astype(str)
    return df


def samakan_tipe(s, ref):
    """Rapikan tipe data sintetis mengikuti data referensi (int tetap int, float 2 desimal, batas min-maks)."""
    s = s[list(ref.columns)].copy()
    for c in ref.columns:
        if pd.api.types.is_numeric_dtype(ref[c]):
            v = pd.to_numeric(s[c], errors="coerce").clip(ref[c].min(), ref[c].max())
            s[c] = v.round(2) if ref[c].dtype.kind == "f" else v.round().astype("Int64").astype(ref[c].dtype)
        else:
            s[c] = s[c].astype(str)
    return s.reset_index(drop=True)


def buat_metadata(train):
    try:
        from sdv.metadata import Metadata
        return Metadata.detect_from_dataframes({cfg.DOMAIN: train})
    except ImportError:
        print("PERINGATAN: sdv belum terpasang, metadata tidak dibuat")
        return None


def siapkan(seed=None):
    """Muat -> buang kolom D -> pisah train (80%) / holdout (20%) -> metadata SDV."""
    seed = cfg.SEED if seed is None else seed
    rng = np.random.default_rng(seed)
    df = muat_data()
    belum = [c for c in df.columns if cfg.PERAN.get(c, "?") == "?"]
    if belum:
        raise ValueError(f"Peran kolom belum diisi di config.PERAN: {belum}")
    kerja = df.drop(columns=[c for c, r in cfg.PERAN.items() if r == "D" and c in df.columns])
    NUM = [c for c in kerja.columns if pd.api.types.is_numeric_dtype(kerja[c])]
    KAT = [c for c in kerja.columns if c not in NUM]
    idx = rng.permutation(len(kerja))
    n_h = int(0.2 * len(kerja))
    holdout = kerja.iloc[idx[:n_h]].reset_index(drop=True)
    train = kerja.iloc[idx[n_h:]].reset_index(drop=True)
    ctx = Ctx(df=df, kerja=kerja, train=train, holdout=holdout, NUM=NUM, KAT=KAT, rng=rng)
    ctx.meta = buat_metadata(train)
    print(f"[data] sumber={cfg.SUMBER} baris={len(df)} train={len(train)} holdout={len(holdout)} "
          f"numerik={len(NUM)} kategorikal={len(KAT)}")
    return ctx


def profil_data(ctx, z=None):
    """Profil kualitas data TANPA mengubah apa pun: nilai ekstrem, kategori langka, kombinasi langka.
    Hasilnya masuk laporan sebagai temuan (bukan alasan menghapus baris)."""
    z = cfg.Z_EKSTREM if z is None else z
    k = ctx.kerja
    lap = {}
    ekstrem = []
    for c in ctx.NUM:
        x = k[c].astype(float)
        med = x.median(); mad = (x - med).abs().median() or 1e-9
        skor = 0.6745 * (x - med) / mad
        for i in k.index[skor.abs() > z]:
            ekstrem.append({"baris": int(i), "kolom": c, "nilai": k.at[i, c], "z_robust": round(float(skor[i]), 1)})
    lap["nilai_ekstrem"] = pd.DataFrame(ekstrem)
    lap["kategori_langka"] = pd.DataFrame([
        {"kolom": c, "nilai": v, "jumlah": int(n)}
        for c in ctx.KAT for v, n in k[c].value_counts().items() if n <= max(3, 0.01 * len(k))])
    lap["kombinasi_langka"] = pd.DataFrame([
        {"kombinasi": "+".join(kmb), "baris_langka": int((k.groupby(kmb)[kmb[0]].transform("size") <= cfg.AMBANG_LANGKA).sum())}
        for kmb in cfg.KOMBINASI_LANGKA if all(c in k.columns for c in kmb)])
    # cek logika sederhana (hanya dilaporkan)
    if {"level_jabatan", "gaji_pokok"} <= set(k.columns):
        med_lv = k.groupby("level_jabatan")["gaji_pokok"].transform("median")
        rasio = k["gaji_pokok"] / med_lv
        lap["gaji_tidak_wajar_vs_level"] = k.loc[(rasio > 2.5) | (rasio < 0.4), ["level_jabatan", "gaji_pokok"]]
    return lap


if __name__ == "__main__":
    c = siapkan()
    for nama, t in profil_data(c).items():
        print(f"\n== {nama} ({len(t)}) ==")
        print(t.head(15).to_string(index=False) if len(t) else "(tidak ada)")

