"""VICKI - generator differential privacy (MST)."""
import time
import numpy as np
import pandas as pd
from config import DP_ALGO, EPS_LIST, JALANKAN, SEED, simpan_sintetis
from alfonsus_data import NUM, kerja, train
from utils_sintetis import samakan_tipe, sint, waktu

# [VICKI] Batas bin publik dan pemeriksaan terhadap data resmi (hanya angka)
BATAS_PUBLIK = {                     # (rendah, tinggi, jumlah_bin) dari kamus data, bukan dari data
    "umur": (18, 66, 12), "masa_kerja_tahun": (0, 40, 10), "gaji_pokok": (0, 40_000_000, 16),
    "tunjangan": (0, 10_000_000, 10), "skor_kinerja": (1.0, 5.0, 8), "hari_sakit_setahun": (0, 30, 10),
}
for c, (lo, hi, k) in BATAS_PUBLIK.items():
    di_luar = int(((kerja[c] < lo) | (kerja[c] > hi)).sum())
    print(f"{c:20s} data [{kerja[c].min()}, {kerja[c].max()}]  bin [{lo}, {hi}]  di luar batas: {di_luar} baris")


# [VICKI] Generator ber-differential privacy
def _tepi(c):
    lo, hi, k = BATAS_PUBLIK[c]; return np.linspace(lo, hi, k + 1)

def ke_bin(d):
    out = pd.DataFrame(index=d.index)
    for c in d.columns:
        if c in NUM:
            e = _tepi(c); i = np.clip(np.digitize(d[c].astype(float), e[1:-1]), 0, len(e) - 2)
            out[c] = ["b%02d" % j for j in i]
        else:
            out[c] = d[c].astype(str)
    return out

def dari_bin(b, ref, rg):
    out = pd.DataFrame(index=b.index)
    for c in b.columns:
        if c in NUM:
            e = _tepi(c); i = b[c].str[1:].astype(int).clip(0, len(e) - 2).to_numpy()
            out[c] = rg.uniform(e[i], e[i + 1])
        else:
            out[c] = b[c]
    return samakan_tipe(out, ref)

if JALANKAN["dp"]:
    from snsynth import Synthesizer
    rg = np.random.default_rng(SEED); tb = ke_bin(train)
    for eps in EPS_LIST:
        t0 = time.time()
        syn = Synthesizer.create(DP_ALGO, epsilon=float(eps), verbose=False)
        syn.fit(tb, preprocessor_eps=0.0, categorical_columns=list(tb.columns))
        nama = f"dp_{DP_ALGO}_eps{float(eps)}"
        sint[nama] = dari_bin(syn.sample(len(train)).reset_index(drop=True), train, rg)
        waktu[nama] = round(time.time() - t0, 1)
        simpan_sintetis(nama, sint[nama], {"lib": "smartnoise-synth", "algo": DP_ALGO, "epsilon": eps, "preprocessor_eps": 0.0,
                                           "bin": {c: list(v) for c, v in BATAS_PUBLIK.items()},
                                           "n": len(train), "detik": waktu[nama]})
        print(f"{nama} selesai {waktu[nama]} dtk")
