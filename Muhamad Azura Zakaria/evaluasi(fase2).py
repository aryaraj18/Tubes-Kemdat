 BAGIAN AZURA  --  Evaluasi utility + privacy + gerbang rilis
==========================================================================
 Semua fungsi menerima ctx (dari data_io.siapkan) dan s (DataFrame sintetis).
   evaluasi_semua(ctx, sint) -> DataFrame hasil (kolom = metrik)   [-> hasil_eksperimen_<Txx>.csv]
   cek_rekaman_langka(ctx, s) -> dict  (pencarian rekaman unik/calon canary yang bocor)
   gerbang_rilis(baris, cek)  -> (lolos: bool, alasan: list)
"""
import time
import numpy as np
import pandas as pd
import config as cfg


def kualitas(ctx, s):
    """Skor kualitas SDMetrics (0-1)."""
    if ctx.meta is not None:
        try:
            try:
                from sdv.evaluation import evaluate_quality                 # SDV 2.x
            except ImportError:
                from sdv.evaluation.single_table import evaluate_quality    # SDV 1.x
            return evaluate_quality(ctx.train, s, ctx.meta, verbose=False).get_score()
        except ImportError:
            pass
    # Fallback tanpa SDV: SDMetrics QualityReport (Column Shapes + Column Pair Trends, sama dengan evaluate_quality)
    from sdmetrics.reports.single_table import QualityReport
    md = {"columns": {c: {"sdtype": "numerical" if c in ctx.NUM else "categorical"} for c in ctx.train.columns}}
    rep = QualityReport()
    rep.generate(ctx.train, s[list(ctx.train.columns)], md, verbose=False)
    return rep.get_score()


def _ke_X(ctx, d, kolom):
    X = d[kolom].copy()
    for c in X.columns:
        if c in ctx.KAT:
            X[c] = pd.Categorical(X[c].astype(str), categories=sorted(ctx.kerja[c].astype(str).unique()))
    return X


def _model():
    from sklearn.ensemble import HistGradientBoostingClassifier
    return HistGradientBoostingClassifier(categorical_features="from_dtype", random_state=cfg.SEED)


def tstr(ctx, s):
    """Train on Synthetic, Test on Real (holdout) dan pembandingnya Train on Real (TRTR)."""
    from sklearn.metrics import balanced_accuracy_score
    fitur = [c for c in ctx.train.columns if c != cfg.TARGET]
    uji_y = ctx.holdout[cfg.TARGET].astype(str)
    ba_s = balanced_accuracy_score(uji_y, _model().fit(_ke_X(ctx, s, fitur), s[cfg.TARGET].astype(str))
                                   .predict(_ke_X(ctx, ctx.holdout, fitur)))
    ba_r = balanced_accuracy_score(uji_y, _model().fit(_ke_X(ctx, ctx.train, fitur), ctx.train[cfg.TARGET].astype(str))
                                   .predict(_ke_X(ctx, ctx.holdout, fitur)))
    return ba_s, ba_r


def r2_gaji(ctx, s, target="gaji_pokok"):
    """Utility kedua (target resign terlalu timpang): R2 prediksi gaji_pokok pada holdout. TSTR vs TRTR."""
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.metrics import r2_score
    fitur = [c for c in ctx.train.columns if c != target]
    def fit(d):
        return HistGradientBoostingRegressor(categorical_features="from_dtype", random_state=cfg.SEED).fit(
            _ke_X(ctx, d, fitur), d[target].astype(float))
    uji = ctx.holdout[target].astype(float); Xh = _ke_X(ctx, ctx.holdout, fitur)
    return r2_score(uji, fit(s).predict(Xh)), r2_score(uji, fit(ctx.train).predict(Xh))


def _mat(ctx, d):
    """Fitur ternormalisasi: numerik dibagi rentang, kategorikal one-hot dengan bobot 1/sqrt(2) (beda kategori = 1)."""
    out = []
    for c in ctx.NUM:
        lo, hi = ctx.kerja[c].min(), ctx.kerja[c].max()
        out.append(((d[c].astype(float) - lo) / max(hi - lo, 1e-9)).to_numpy()[:, None])
    for c in ctx.KAT:
        kat = sorted(ctx.kerja[c].astype(str).unique())
        out.append(np.stack([(d[c].astype(str) == k).to_numpy(float) for k in kat], 1) / np.sqrt(2))
    return np.hstack(out)


def jarak_terdekat(ctx, a, b, blok=200):
    A, B = _mat(ctx, a), _mat(ctx, b)
    res = []
    for i in range(0, len(A), blok):
        d = np.sqrt(((A[i:i + blok, None, :] - B[None, :, :]) ** 2).sum(-1))
        res.append(d.min(1))
    return np.concatenate(res)


def exact_match_rate(ctx, s):
    k = list(ctx.train.columns)
    return s[k].astype(str).merge(ctx.train[k].astype(str).drop_duplicates(), how="inner").shape[0] / len(s)


def dcr(ctx, s, ulang=20):
    """DCR (jarak ke rekaman terdekat): median dan persentil ke-5, sintetis -> train vs -> holdout.
    Train disampel seukuran holdout (adil) dan DIULANG `ulang` kali lalu dirata-rata, agar satu sampel
    tidak kebetulan melewatkan rekaman yang disalin. Persentil ke-5 peka terhadap sebagian kecil baris yang dihafal
    (median bisa tetap normal walau 20% baris adalah salinan).
    Mengembalikan (med_train, med_holdout, p5_train, p5_holdout)."""
    d_ho = jarak_terdekat(ctx, s, ctx.holdout)
    med, p5 = [], []
    for i in range(ulang):
        tr = ctx.train.sample(len(ctx.holdout), random_state=cfg.SEED + i)
        d = jarak_terdekat(ctx, s, tr); med.append(np.median(d)); p5.append(np.percentile(d, 5))
    return float(np.mean(med)), float(np.median(d_ho)), float(np.mean(p5)), float(np.percentile(d_ho, 5))


def mia_auc(ctx, s, n=200):
    """Membership inference: skor = -jarak ke data sintetis terdekat. AUC ~ 0,5 = penyerang tidak bisa membedakan."""
    from sklearn.metrics import roc_auc_score
    m = ctx.train.sample(min(n, len(ctx.holdout)), random_state=cfg.SEED)
    h = ctx.holdout.sample(min(n, len(ctx.holdout)), random_state=cfg.SEED)
    skor = -np.concatenate([jarak_terdekat(ctx, m, s), jarak_terdekat(ctx, h, s)])
    return roc_auc_score(np.r_[np.ones(len(m)), np.zeros(len(h))], skor)


def mia_auc_ci(ctx, s, n=200, b=200):
    """AUC MIA + selang kepercayaan 95% lewat bootstrap (holdout kecil, hasil satu angka berisik)."""
    from sklearn.metrics import roc_auc_score
    m = ctx.train.sample(min(n, len(ctx.holdout)), random_state=cfg.SEED)
    h = ctx.holdout.sample(min(n, len(ctx.holdout)), random_state=cfg.SEED)
    sm, sh = -jarak_terdekat(ctx, m, s), -jarak_terdekat(ctx, h, s)
    rng = np.random.default_rng(cfg.SEED); aucs = []
    for _ in range(b):
        a, c = rng.choice(sm, len(sm)), rng.choice(sh, len(sh))
        aucs.append(roc_auc_score(np.r_[np.ones(len(a)), np.zeros(len(c))], np.r_[a, c]))
    return float(np.mean(aucs)), float(np.percentile(aucs, 2.5)), float(np.percentile(aucs, 97.5))


def attribute_inference(ctx, s, atribut, kolom_q=None):
    """Penyerang melatih model pada data SINTETIS: tebak atribut sensitif dari kolom Q.
    Kebocoran = akurasi pada anggota train > akurasi pada non-anggota (holdout). Numerik dibagi 3 kelas (tersil)."""
    from sklearn.metrics import balanced_accuracy_score
    q = [c for c in (kolom_q or cfg.KOLOM_Q) if c in ctx.kerja.columns and c != atribut]
    if atribut in ctx.NUM:
        e = np.quantile(ctx.train[atribut].astype(float), [1 / 3, 2 / 3])
        kelas = lambda d: pd.Series(np.digitize(d[atribut].astype(float), e), index=d.index).astype(str)
    else:
        kelas = lambda d: d[atribut].astype(str)
    clf = _model().fit(_ke_X(ctx, s, q), kelas(s))
    n = min(len(ctx.train), len(ctx.holdout))
    mem = ctx.train.sample(n, random_state=cfg.SEED); non = ctx.holdout.sample(n, random_state=cfg.SEED)
    a_m = balanced_accuracy_score(kelas(mem), clf.predict(_ke_X(ctx, mem, q)))
    a_n = balanced_accuracy_score(kelas(non), clf.predict(_ke_X(ctx, non, q)))
    return {"atribut": atribut, "acc_anggota": round(a_m, 3), "acc_bukan_anggota": round(a_n, 3),
            "selisih": round(a_m - a_n, 3), "baseline_acak": round(1 / kelas(ctx.train).nunique(), 3)}


def rekaman_berisiko(ctx):
    """Rekaman asli (train) yang berisiko dihafal: kombinasi Q langka ATAU nilai numerik ekstrem.
    Ini juga sasaran canary pengampu. Hanya DICARI, tidak pernah dihapus dari data latih."""
    k = ctx.train
    ada = pd.Series(False, index=k.index)
    for kmb in cfg.KOMBINASI_LANGKA:
        if all(c in k.columns for c in kmb):
            ada |= k.groupby(kmb)[kmb[0]].transform("size") <= cfg.AMBANG_LANGKA
    for c in ctx.NUM:
        x = k[c].astype(float); med = x.median(); mad = (x - med).abs().median() or 1e-9
        ada |= (0.6745 * (x - med) / mad).abs() > cfg.Z_EKSTREM
    return k[ada]


def cek_rekaman_langka(ctx, s):
    r = rekaman_berisiko(ctx)
    if len(r) == 0:
        return {"n_berisiko": 0, "n_identik": 0, "n_nyaris_identik": 0, "jarak_min": float("nan")}
    kol = list(ctx.train.columns)
    ident = r[kol].astype(str).merge(s[kol].astype(str).drop_duplicates(), how="inner").shape[0]
    d = jarak_terdekat(ctx, r, s)
    return {"n_berisiko": int(len(r)), "n_identik": int(ident),
            "n_nyaris_identik": int((d <= cfg.AMBANG_DEKAT).sum()), "jarak_min": round(float(d.min()), 4)}


def evaluasi_semua(ctx, sint):
    hasil = []
    for nama, s in sint.items():
        t0 = time.time()
        ba_s, ba_r = tstr(ctx, s)
        r2_s, r2_r = r2_gaji(ctx, s)
        d_tr, d_ho, p5_tr, p5_ho = dcr(ctx, s)
        cek = cek_rekaman_langka(ctx, s)
        mia, mia_lo, mia_hi = mia_auc_ci(ctx, s)
        baris = {"generator": nama, "kualitas_sdmetrics": round(kualitas(ctx, s), 3),
                 "TSTR_bal_acc": round(ba_s, 3), "TRTR_bal_acc": round(ba_r, 3),
                 "rasio_TSTR": round(ba_s / max(ba_r, 1e-9), 3),
                 "R2_gaji_TSTR": round(r2_s, 3), "R2_gaji_TRTR": round(r2_r, 3),
                 "rasio_R2_gaji": round(r2_s / max(r2_r, 1e-9), 3),
                 "exact_match": round(exact_match_rate(ctx, s), 4),
                 "DCR_train": round(d_tr, 4), "DCR_holdout": round(d_ho, 4),
                 "DCR_p5_train": round(p5_tr, 4), "DCR_p5_holdout": round(p5_ho, 4),
                 "MIA_AUC": round(mia_auc(ctx, s), 3),
                 "MIA_CI_low": round(mia_lo, 3), "MIA_CI_high": round(mia_hi, 3),
                 "langka_berisiko": cek["n_berisiko"], "langka_identik": cek["n_identik"],
                 "langka_nyaris_identik": cek["n_nyaris_identik"],
                 "detik_latih": ctx.waktu.get(nama, float("nan"))}
        for a in cfg.ATRIBUT_UJI:
            if a in ctx.kerja.columns:
                ai = attribute_inference(ctx, s, a)
                baris[f"AI_{a}_selisih"] = ai["selisih"]
                baris[f"AI_{a}_acc_anggota"] = ai["acc_anggota"]
        baris["detik_eval"] = round(time.time() - t0, 1)
        hasil.append(baris)
        print(f"[eval] {nama}: kualitas={baris['kualitas_sdmetrics']} TSTR={baris['TSTR_bal_acc']} "
              f"MIA={baris['MIA_AUC']} exact={baris['exact_match']}")
    return pd.DataFrame(hasil)


def gerbang_rilis(baris, cek):  # baris = satu baris tabel hasil (dict/Series)
    """Syarat minimal sebelum sebuah kandidat boleh dirilis. Mengembalikan (lolos, daftar_alasan_gagal)."""
    alasan = []
    q = baris.get("kualitas_sdmetrics")
    if q != q or q < cfg.MIN_KUALITAS:
        alasan.append(f"kualitas {q} < {cfg.MIN_KUALITAS} (atau tidak terhitung)")
    if baris["rasio_TSTR"] < cfg.MIN_RASIO_TSTR:
        alasan.append(f"rasio TSTR {baris['rasio_TSTR']} < {cfg.MIN_RASIO_TSTR}")
    if baris.get("rasio_R2_gaji", 1) < cfg.MIN_RASIO_TSTR:
        alasan.append(f"rasio R2 gaji {baris['rasio_R2_gaji']} < {cfg.MIN_RASIO_TSTR}")
    if baris["exact_match"] > 0:
        alasan.append(f"exact match {baris['exact_match']} > 0 (ada baris sintetis identik dengan baris asli)")
    if cek["n_identik"] > 0 or cek["n_nyaris_identik"] > 0:
        alasan.append(f"rekaman langka bocor: identik={cek['n_identik']}, nyaris identik={cek['n_nyaris_identik']}")
    if baris.get("MIA_AUC", 0.5) > cfg.MAX_MIA_AUC:
        alasan.append(f"MIA AUC {baris['MIA_AUC']} > {cfg.MAX_MIA_AUC}")
    rasio_dcr = baris["DCR_train"] / max(baris["DCR_holdout"], 1e-9)
    if rasio_dcr < cfg.MIN_DCR_RASIO:
        alasan.append(f"DCR median train/holdout {rasio_dcr:.2f} < {cfg.MIN_DCR_RASIO} (indikasi menghafal)")
    p5_tr, p5_ho = baris.get("DCR_p5_train"), baris.get("DCR_p5_holdout")
    if p5_tr is not None and p5_tr < cfg.MIN_DCR_RASIO * max(p5_ho, 1e-9):
        alasan.append(f"DCR persentil-5 train {p5_tr} jauh < holdout {p5_ho} (sebagian baris disalin)")
    for a in cfg.ATRIBUT_UJI:
        k = f"AI_{a}_selisih"
        if k in baris and baris[k] > cfg.MAX_AI_SELISIH:
            alasan.append(f"attribute inference {a}: selisih {baris[k]} > {cfg.MAX_AI_SELISIH}")
    return (len(alasan) == 0, alasan)
