"""AZURA - tabel hasil eksperimen dan kurva."""
import matplotlib
matplotlib.use("Agg")
import numpy as np
import pandas as pd
from config import DIR_HASIL, TIM
from utils_sintetis import sint, waktu
# impor generator mengisi "sint"
import alfonsus_gaussian_copula, vicki_ctgan, vicki_dp, vicki_smote
from azura_privacy import metrik_lengkap

# [AZURA] Tabel hasil
hasil = [metrik_lengkap(nama, s, waktu.get(nama, float("nan"))) for nama, s in sint.items()]
tabel = pd.DataFrame(hasil)
tabel.to_csv(DIR_HASIL / f"hasil_eksperimen_{TIM}.csv", index=False)
print(tabel.to_string(index=False))


# [AZURA] Kurva privacy-utility, DCR, dan pengaruh epsilon
import matplotlib.pyplot as plt
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.errorbar(tabel.MIA_AUC, tabel.TSTR_bal_acc, xerr=tabel.MIA_AUC_sd, fmt="o", capsize=3)
for _, r in tabel.iterrows():
    ax.annotate(r.generator, (r.MIA_AUC, r.TSTR_bal_acc), fontsize=8, xytext=(4, 4), textcoords="offset points")
ax.axvline(0.5, ls="--", c="grey"); ax.set_xlabel("MIA AUC (makin dekat 0,5 makin privat)")
ax.set_ylabel("TSTR balanced accuracy (utility)"); ax.set_title("Kurva privacy-utility (rilis v2)")
plt.tight_layout(); plt.savefig(DIR_HASIL / f"kurva_privacy_utility_{TIM}.png", dpi=160); plt.close()

fig, ax = plt.subplots(figsize=(7, 4.5)); x = np.arange(len(tabel)); w = 0.38
ax.bar(x - w/2, tabel.DCR_train, w, label="ke train"); ax.bar(x + w/2, tabel.DCR_holdout, w, label="ke holdout")
ax.set_xticks(x); ax.set_xticklabels(tabel.generator, rotation=30, ha="right", fontsize=8)
ax.set_ylabel("median DCR"); ax.set_title("DCR: ke train jauh lebih kecil dari ke holdout = menghafal"); ax.legend()
plt.tight_layout(); plt.savefig(DIR_HASIL / f"dcr_train_vs_holdout_{TIM}.png", dpi=160); plt.close()

dp = tabel[tabel.generator.str.startswith("dp_")].copy()
if len(dp) >= 2:
    dp["eps"] = dp.generator.str.extract(r"eps([0-9.]+)").astype(float); dp = dp.sort_values("eps")
    fig, a1 = plt.subplots(figsize=(6.5, 4.5)); a2 = a1.twinx()
    a1.plot(dp.eps, dp.TSTR_bal_acc, "o-", c="tab:blue"); a2.plot(dp.eps, dp.MIA_AUC, "s--", c="tab:red")
    a1.set_xlabel("epsilon"); a1.set_ylabel("TSTR bal. acc", color="tab:blue"); a2.set_ylabel("MIA AUC", color="tab:red")
    a1.set_title("Pengaruh epsilon pada utility dan privasi")
    plt.tight_layout(); plt.savefig(DIR_HASIL / f"kurva_epsilon_{TIM}.png", dpi=160); plt.close()
