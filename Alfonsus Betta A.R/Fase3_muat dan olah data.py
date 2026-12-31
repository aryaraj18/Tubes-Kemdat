"""ALFONSUS - muat data, klasifikasi kolom, profil, split train/holdout."""
import os
import numpy as np
import pandas as pd
from config import (DOMAIN, KONFIG, SEED, SUMBER, catat_parameter, rng, tampil)

# [ALFONSUS] Muat data asli resmi dari PostgreSQL zona asli
assert SUMBER == "asli", "Fase 3 wajib memakai data asli resmi"

def muat_data():
    import psycopg2
    con = psycopg2.connect(
        host=os.environ["PG_HOST"],
        dbname=os.environ["PG_DB"],
        user="analis",
        password=os.environ["PG_ANALIS_PASSWORD"]
    )
    try:
        with con.cursor() as cur:
            cur.execute("SELECT asli.baca_data_asli(%s)", (os.environ["KUNCI_DATA"],))
            baris = [r[0] for r in cur.fetchall()]
        con.commit()
    finally:
        con.close()
    d = pd.DataFrame(baris)
    for c in KONFIG[DOMAIN]["id"]:
        d[c] = d[c].astype(str)
    return d

df = muat_data()
assert df.shape == (2005, 15), f"ukuran {df.shape}: harus (2005, 15). Bila 4010, kosongkan tabel lalu muat ulang."
assert df["nip"].is_unique, "nip tidak unik: data lama dan baru kemungkinan tercampur"
print("jumlah gaji_pokok:", int(df["gaji_pokok"].sum()), "<- cocokkan dengan hitungan di host")
tampil(df)


# [ALFONSUS] Klasifikasi kolom (dari Fase 1) dan pembuangan kolom D
PERAN = {
    "nip": "D", "nama": "D",
    "jenis_kelamin": "Q", "umur": "Q", "pendidikan": "Q", "departemen": "Q", "level_jabatan": "Q",
    "kota_kantor": "Q", "masa_kerja_tahun": "Q", "status_kontrak": "Q",
    "gaji_pokok": "S", "tunjangan": "S", "skor_kinerja": "S", "hari_sakit_setahun": "S", "resign_12_bulan": "S",
}
belum = [c for c in df.columns if PERAN.get(c, "?") == "?"]
if belum: print("PERINGATAN: peran belum diisi:", belum)

kerja = df.drop(columns=[c for c, r in PERAN.items() if r == "D" and c in df.columns])   # NIP dan nama dibuang
NUM = [c for c in kerja.columns if pd.api.types.is_numeric_dtype(kerja[c])]
KAT = [c for c in kerja.columns if c not in NUM]
KOLOM_Q = [c for c, r in PERAN.items() if r == "Q" and c in kerja.columns]
ATRIBUT_UJI = ["gaji_pokok", "hari_sakit_setahun"]      # atribut S untuk attribute inference
print("dibuang (D):", [c for c, r in PERAN.items() if r == "D"])
print("numerik:", NUM); print("kategorikal:", KAT)
catat_parameter("preprocessing", {"kolom_dibuang": [c for c, r in PERAN.items() if r == "D"],
                                  "kolom_generator": list(kerja.columns), "numerik": NUM, "kategorikal": KAT})


# [ALFONSUS] Profil data (hanya melaporkan jumlah)
Z_EKSTREM = 6.0                 # ambang z-robust (MAD)
KOMBINASI_LANGKA = [["level_jabatan", "departemen", "kota_kantor"], ["pendidikan", "level_jabatan"], ["umur", "level_jabatan"]]
AMBANG_LANGKA = 1               # kombinasi yang muncul <= nilai ini dianggap langka

def profil_data():
    lap = {}
    ek = []
    for c in NUM:
        x = kerja[c].astype(float); med = x.median(); mad = (x - med).abs().median() or 1e-9
        z = 0.6745 * (x - med) / mad
        for i in kerja.index[z.abs() > Z_EKSTREM]:
            ek.append({"baris": int(i), "kolom": c, "nilai": kerja.at[i, c], "z_robust": round(float(z[i]), 1)})
    lap["nilai_ekstrem"] = pd.DataFrame(ek)
    lap["kategori_langka"] = pd.DataFrame([{"kolom": c, "nilai": v, "jumlah": int(n)} for c in KAT
                                           for v, n in kerja[c].value_counts().items() if n <= max(3, 0.01 * len(kerja))])
    lap["kombinasi_langka"] = pd.DataFrame([{"kombinasi": "+".join(k), "baris_langka":
        int((kerja.groupby(k)[k[0]].transform("size") <= AMBANG_LANGKA).sum())} for k in KOMBINASI_LANGKA])
    med = kerja.groupby("level_jabatan")["gaji_pokok"].transform("median")
    r = kerja["gaji_pokok"] / med
    lap["gaji_tidak_wajar_vs_level"] = kerja.loc[(r > 2.5) | (r < 0.4), ["level_jabatan", "gaji_pokok"]]
    return lap

profil = profil_data()
for nama, t in profil.items():
    print(f"{nama:28s} {len(t)} baris")
catat_parameter("profil_jumlah", {nama: int(len(t)) for nama, t in profil.items()})
print(profil["kombinasi_langka"])


# [ALFONSUS] Split train / holdout
idx = rng.permutation(len(kerja))
n_h = int(0.2 * len(kerja))
holdout = kerja.iloc[idx[:n_h]].reset_index(drop=True)
train = kerja.iloc[idx[n_h:]].reset_index(drop=True)
print(len(train), len(holdout))
catat_parameter("split", {"train": len(train), "holdout": len(holdout), "proporsi_holdout": 0.2, "seed": SEED})
