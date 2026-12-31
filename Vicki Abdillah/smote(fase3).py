"""VICKI - pembanding SMOTE."""
import time
import numpy as np
import pandas as pd
from config import JALANKAN, SEED, TARGET, simpan_sintetis
from alfonsus_data import KAT, train
from utils_sintetis import samakan_tipe, sint, waktu

# [VICKI] SMOTE (pembanding)
if JALANKAN["smote"]:
    from imblearn.over_sampling import SMOTENC
    def smote_sintetis(data, n, kolom_kelas=TARGET, seed=SEED):
        X = data.drop(columns=[kolom_kelas]); y = data[kolom_kelas].astype(str)
        kat_idx = [X.columns.get_loc(c) for c in X.columns if c in KAT]
        target_n = {k: v + int(np.ceil(n * v / len(y))) for k, v in y.value_counts().items()}
        sm = SMOTENC(categorical_features=kat_idx, sampling_strategy=target_n, random_state=seed, k_neighbors=5)
        Xr, yr = sm.fit_resample(X, y)
        baru = pd.concat([Xr.iloc[len(X):], yr.iloc[len(X):]], axis=1).sample(n, random_state=seed)
        return samakan_tipe(baru[data.columns], data)
    t0 = time.time()
    sint["smote"] = smote_sintetis(train, len(train))
    waktu["smote"] = round(time.time() - t0, 1)
    simpan_sintetis("smote", sint["smote"], {"lib": "imblearn.SMOTENC", "k_neighbors": 5, "n": len(train), "detik": waktu["smote"]})
    print(f"selesai {waktu['smote']} dtk")
print("generator selesai:", list(sint))
