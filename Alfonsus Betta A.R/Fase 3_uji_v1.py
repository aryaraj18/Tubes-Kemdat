"""ALFONSUS & AZURA - uji rilis v1 lama terhadap data resmi."""
import numpy as np
import pandas as pd
from config import DIR_ARSIP, DIR_HASIL, catat_parameter
from alfonsus_data import kerja
from utils_sintetis import samakan_tipe
from azura_privacy import (AMBANG_DEKAT, cek_rekaman_langka, exact_match_rate,
                           jarak_terdekat, metrik_lengkap)

# [ALFONSUS & AZURA] Uji v1 lama terhadap data resmi
kandidat_path = [DIR_ARSIP / "rilis_v1_T04.csv", DIR_HASIL / "rilis_v1_T04.csv"]
path_v1 = next((p for p in kandidat_path if p.exists()), None)
v1, hasil_v1, baris_v1 = None, None, None
if path_v1 is None:
    print("rilis_v1_T04.csv tidak ditemukan. Letakkan di:", DIR_ARSIP)
else:
    v1 = samakan_tipe(pd.read_csv(path_v1), kerja)
    cek_v1 = cek_rekaman_langka(v1)
    d = jarak_terdekat(v1, kerja)
    hasil_v1 = {"exact_match_vs_asli": round(exact_match_rate(v1, ref=kerja), 4),
                "rekaman_berisiko": cek_v1["n_berisiko"], "identik": cek_v1["n_identik"],
                "nyaris_identik": cek_v1["n_nyaris_identik"],
                "baris_v1_jarak<0.05": int((d <= AMBANG_DEKAT).sum()), "median_DCR": round(float(np.median(d)), 4)}
    print(hasil_v1)    # hanya angka, jangan tampilkan baris data asli
    catat_parameter("uji_v1_vs_data_resmi", hasil_v1)
    baris_v1 = metrik_lengkap("v1_lama_T04", v1)
    print("MIA AUC v1:", baris_v1["MIA_AUC"], "| kualitas:", baris_v1["kualitas_sdmetrics"], "| TSTR:", baris_v1["TSTR_bal_acc"])
