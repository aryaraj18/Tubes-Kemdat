AZURA  --  Grafik (kurva privacy-utility, DCR, kebocoran)
==========================================================================
 Semua fungsi menyimpan PNG ke hasil/ dan mengembalikan path-nya.
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import config as cfg


def _simpan(fig, nama):
    cfg.DIR_HASIL.mkdir(exist_ok=True)
    p = cfg.DIR_HASIL / f"{nama}_{cfg.TIM}.png"
    fig.tight_layout(); fig.savefig(p, dpi=160); plt.close(fig)
    return p


def kurva_privacy_utility(tabel):
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.scatter(tabel.MIA_AUC, tabel.rasio_R2_gaji, s=60)
    for _, r in tabel.iterrows():
        ax.annotate(r.generator, (r.MIA_AUC, r.rasio_R2_gaji), fontsize=8, xytext=(4, 4), textcoords="offset points")
    ax.axvline(0.5, ls="--", c="grey")
    ax.set_xlabel("MIA AUC (makin dekat 0,5 makin privat)"); ax.axhline(cfg.MIN_RASIO_TSTR, ls=":", c="green"); ax.axvline(cfg.MAX_MIA_AUC, ls=":", c="red")
    ax.set_ylabel("Rasio R2 gaji TSTR/TRTR (utility)")
    ax.set_title("Kurva privacy-utility")
    return _simpan(fig, "kurva_privacy_utility")


def dcr_train_vs_holdout(tabel):
    fig, ax = plt.subplots(figsize=(7, 4.5)); x = np.arange(len(tabel)); w = 0.38
    ax.bar(x - w / 2, tabel.DCR_train, w, label="ke train"); ax.bar(x + w / 2, tabel.DCR_holdout, w, label="ke holdout")
    ax.set_xticks(x); ax.set_xticklabels(tabel.generator, rotation=30, ha="right", fontsize=8)
    ax.set_ylabel("median DCR"); ax.set_title("DCR: jika ke train jauh lebih kecil daripada ke holdout = menghafal")
    ax.legend()
    return _simpan(fig, "dcr_train_vs_holdout")


def kurva_epsilon(tabel):
    dp = tabel[tabel.generator.str.startswith("dp_")].copy()
    if len(dp) < 2:
        return None
    dp["eps"] = dp.generator.str.extract(r"eps([0-9.]+)", expand=False).astype(float)
    dp = dp.sort_values("eps")
    fig, ax1 = plt.subplots(figsize=(6.5, 4.5)); ax2 = ax1.twinx()
    ax1.plot(dp.eps, dp.rasio_R2_gaji, "o-", c="tab:blue", label="rasio R2"); ax2.plot(dp.eps, dp.MIA_AUC, "s--", c="tab:red", label="MIA AUC")
    ax1.set_xlabel("epsilon"); ax1.set_ylabel("Rasio R2 gaji", color="tab:blue"); ax2.set_ylabel("MIA AUC", color="tab:red")
    ax1.set_title("Pengaruh epsilon pada utility dan privasi")
    return _simpan(fig, "kurva_epsilon")


def semua(tabel):
    return [p for p in (kurva_privacy_utility(tabel), dcr_train_vs_holdout(tabel), kurva_epsilon(tabel)) if p]
