"""
==========================================================================
 BAGIAN Vicki Abdillah  --  Pembanding augmentasi SMOTE (bukan generator privat)
==========================================================================
 bangkitkan(ctx) -> {"smote": DataFrame}
 SMOTE membuat titik baru DI ANTARA dua rekaman asli bertetangga -> hipotesis: lebih bocor
 daripada Gaussian Copula. Buktikan dengan DCR dan MIA.
"""
import time
import numpy as np
import pandas as pd
import config as cfg
from data_io import samakan_tipe


def bangkitkan(ctx, n=None, seed=None):
    from imblearn.over_sampling import SMOTENC
    seed = cfg.SEED if seed is None else seed
    n = n or len(ctx.train)
    data = ctx.train
    t0 = time.time()
    X = data.drop(columns=[cfg.TARGET]); y = data[cfg.TARGET].astype(str)
    kat_idx = [X.columns.get_loc(c) for c in X.columns if c in ctx.KAT]
    target_n = {k: v + int(np.ceil(n * v / len(y))) for k, v in y.value_counts().items()}
    sm = SMOTENC(categorical_features=kat_idx, sampling_strategy=target_n, random_state=seed, k_neighbors=5)
    Xr, yr = sm.fit_resample(X, y)
    baru = pd.concat([Xr.iloc[len(X):], yr.iloc[len(X):]], axis=1).sample(n, random_state=seed)
    s = samakan_tipe(baru[data.columns], data)
    ctx.waktu["smote"] = round(time.time() - t0, 1)
    print(f"[smote] selesai {ctx.waktu['smote']} dtk")
    return {"smote": s}
