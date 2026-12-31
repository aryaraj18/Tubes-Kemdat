"""AZURA - evaluasi privacy."""
import time
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
from config import N_SEED_MIA, SEED
from alfonsus_data import (AMBANG_LANGKA, ATRIBUT_UJI, KAT, KOLOM_Q, KOMBINASI_LANGKA,
                           NUM, Z_EKSTREM, holdout, kerja, train)
from azura_utility import ke_X, kualitas, model_baru, tstr

# [AZURA] Privacy
AMBANG_DEKAT = 0.05     # jarak ternormalisasi di bawah ini = "nyaris identik"

def _mat(d):
    """Fitur ternormalisasi: numerik dibagi rentang, kategorikal one-hot berbobot 1/sqrt(2) (beda kategori = 1)."""
    out = []
    for c in NUM:
        lo, hi = kerja[c].min(), kerja[c].max()
        out.append(((d[c].astype(float) - lo) / max(hi - lo, 1e-9)).to_numpy()[:, None])
    for c in KAT:
        kat = sorted(kerja[c].astype(str).unique())
        out.append(np.stack([(d[c].astype(str) == k).to_numpy(float) for k in kat], 1) / np.sqrt(2))
    return np.hstack(out)

def jarak_terdekat(a, b, blok=200):
    A, B = _mat(a), _mat(b); res = []
    for i in range(0, len(A), blok):
        res.append(np.sqrt(((A[i:i+blok, None, :] - B[None, :, :]) ** 2).sum(-1)).min(1))
    return np.concatenate(res)

def exact_match_rate(s, ref=train):
    k = list(ref.columns)
    return s[k].astype(str).merge(ref[k].astype(str).drop_duplicates(), how="inner").shape[0] / len(s)

def dcr(s):
    tr = train.sample(len(holdout), random_state=SEED)       # train disampel seukuran holdout agar adil
    return np.median(jarak_terdekat(s, tr)), np.median(jarak_terdekat(s, holdout))

def mia_auc(s, n=300, seed=SEED):
    m = train.sample(n, random_state=seed); h = holdout.sample(n, random_state=seed)
    skor = -np.concatenate([jarak_terdekat(m, s), jarak_terdekat(h, s)])
    return roc_auc_score(np.r_[np.ones(n), np.zeros(n)], skor)

def mia_auc_rata(s, seeds=N_SEED_MIA):
    a = [mia_auc(s, seed=k) for k in seeds]
    return round(float(np.mean(a)), 3), round(float(np.std(a)), 3)

def attribute_inference(s, atribut, kolom_q=None):
    q = [c for c in (kolom_q or KOLOM_Q) if c in kerja.columns and c != atribut]
    if atribut in NUM:
        e = np.quantile(train[atribut].astype(float), [1/3, 2/3])
        kelas = lambda d: pd.Series(np.digitize(d[atribut].astype(float), e), index=d.index).astype(str)
    else:
        kelas = lambda d: d[atribut].astype(str)
    clf = model_baru().fit(ke_X(s, q), kelas(s))
    n = min(len(train), len(holdout))
    mem, non = train.sample(n, random_state=SEED), holdout.sample(n, random_state=SEED)
    a_m = balanced_accuracy_score(kelas(mem), clf.predict(ke_X(mem, q)))
    a_n = balanced_accuracy_score(kelas(non), clf.predict(ke_X(non, q)))
    return {"acc_anggota": round(a_m, 3), "acc_bukan_anggota": round(a_n, 3), "selisih": round(a_m - a_n, 3)}

def rekaman_berisiko():
    """Rekaman berisiko dihafal (calon canary): kombinasi Q langka ATAU nilai ekstrem, di SELURUH data asli. Hanya dicari, tidak dihapus."""
    ada = pd.Series(False, index=kerja.index)
    for k in KOMBINASI_LANGKA:
        ada |= kerja.groupby(k)[k[0]].transform("size") <= AMBANG_LANGKA
    for c in NUM:
        x = kerja[c].astype(float); med = x.median(); mad = (x - med).abs().median() or 1e-9
        ada |= (0.6745 * (x - med) / mad).abs() > Z_EKSTREM
    return kerja[ada]

def cek_rekaman_langka(s):
    r = rekaman_berisiko()
    if len(r) == 0: return {"n_berisiko": 0, "n_identik": 0, "n_nyaris_identik": 0}
    kol = list(kerja.columns)
    ident = r[kol].astype(str).merge(s[kol].astype(str).drop_duplicates(), how="inner").shape[0]
    d = jarak_terdekat(r, s)
    return {"n_berisiko": int(len(r)), "n_identik": int(ident), "n_nyaris_identik": int((d <= AMBANG_DEKAT).sum())}

def metrik_lengkap(nama, s, detik_latih=float("nan")):
    """Semua metrik utility dan privacy untuk satu set data (generator atau rilis lama)."""
    t0 = time.time()
    ba_s, ba_r = tstr(s); d_tr, d_ho = dcr(s); cek = cek_rekaman_langka(s); mia_m, mia_sd = mia_auc_rata(s)
    baris = {"generator": nama, "kualitas_sdmetrics": round(kualitas(s), 3),
             "TSTR_bal_acc": round(ba_s, 3), "TRTR_bal_acc": round(ba_r, 3), "rasio_TSTR": round(ba_s / max(ba_r, 1e-9), 3),
             "exact_match": round(exact_match_rate(s, ref=kerja), 4), "DCR_train": round(d_tr, 4), "DCR_holdout": round(d_ho, 4),
             "MIA_AUC": mia_m, "MIA_AUC_sd": mia_sd,
             "langka_berisiko": cek["n_berisiko"], "langka_identik": cek["n_identik"], "langka_nyaris_identik": cek["n_nyaris_identik"],
             "detik_latih": detik_latih}
    for a in ATRIBUT_UJI:
        ai = attribute_inference(s, a)
        baris[f"AI_{a}_selisih"] = ai["selisih"]; baris[f"AI_{a}_acc_anggota"] = ai["acc_anggota"]
    baris["detik_eval"] = round(time.time() - t0, 1)
    return baris
