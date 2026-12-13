"""
==========================================================================
 BAGIAN Vicki Abdillah  --  Generator ber-differential privacy (SmartNoise Synth)
==========================================================================
 bangkitkan(ctx) -> {"dp_mst_eps1.0": df, "dp_mst_eps5.0": df, ...}  (minimal 2 nilai epsilon)

 Alur: kolom numerik di-BINNING dengan batas PUBLIK (config.BATAS_PUBLIK, bukan dari data) ->
       semua kolom jadi kategorikal -> synthesizer DP (MST/AIM) -> bin dikembalikan ke angka
       dengan mengambil nilai acak seragam di dalam bin.
 Catatan untuk laporan: nilai di luar batas publik dimasukkan ke bin ujung (clip), dan resolusi bin
 membatasi akurasi (gaji dibulatkan ke lebar bin) -- jelaskan pilihan bin ini.
"""
import time
import numpy as np
import pandas as pd
import config as cfg
from data_io import samakan_tipe


def _tepi(c):
    lo, hi, k = cfg.BATAS_PUBLIK[c]
    return np.linspace(lo, hi, k + 1)


def ke_bin(d, ctx):
    out = pd.DataFrame(index=d.index)
    for c in d.columns:
        if c in ctx.NUM:
            e = _tepi(c)
            idx = np.clip(np.digitize(d[c].astype(float), e[1:-1]), 0, len(e) - 2)
            out[c] = ["b%02d" % i for i in idx]
        else:
            out[c] = d[c].astype(str)
    return out


def dari_bin(b, ctx, ref, rng):
    out = pd.DataFrame(index=b.index)
    for c in b.columns:
        if c in ctx.NUM:
            e = _tepi(c)
            i = b[c].str[1:].astype(int).clip(0, len(e) - 2).to_numpy()
            out[c] = rng.uniform(e[i], e[i + 1])
        else:
            out[c] = b[c]
    return samakan_tipe(out, ref)


def bangkitkan(ctx, n=None, eps_list=None, algo=None):
    from snsynth import Synthesizer
    n = n or len(ctx.train)
    eps_list = eps_list or cfg.EPS_DP
    algo = algo or cfg.DP_ALGO
    rng = np.random.default_rng(cfg.SEED)
    tb = ke_bin(ctx.train, ctx)
    hasil = {}
    for eps in eps_list:
        t0 = time.time()
        syn = Synthesizer.create(algo, epsilon=float(eps), verbose=False)
        syn.fit(tb, preprocessor_eps=0.0, categorical_columns=list(tb.columns))
        s = dari_bin(syn.sample(n).reset_index(drop=True), ctx, ctx.train, rng)
        nama = f"dp_{algo}_eps{float(eps)}"
        hasil[nama] = s
        ctx.waktu[nama] = round(time.time() - t0, 1)
        print(f"[{nama}] selesai {ctx.waktu[nama]} dtk")
    return hasil
