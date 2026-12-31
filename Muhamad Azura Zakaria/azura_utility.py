"""AZURA - evaluasi utility (SDMetrics dan TSTR)."""
import pandas as pd
from config import DOMAIN, SEED, TARGET
from alfonsus_data import KAT, holdout, kerja, train
from utils_sintetis import meta

# [AZURA] Utility: SDMetrics dan TSTR
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score, roc_auc_score
try:
    from sdv.evaluation import evaluate_quality                 # SDV 2.x
except ImportError:
    try: from sdv.evaluation.single_table import evaluate_quality    # SDV 1.x
    except ImportError: evaluate_quality = None

def kualitas(s):
    if evaluate_quality is None or meta is None: return float("nan")
    return evaluate_quality(train, s, meta, verbose=False).get_score()

def ke_X(d, kolom):
    X = d[kolom].copy()
    for c in X.columns:
        if c in KAT:
            X[c] = pd.Categorical(X[c].astype(str), categories=sorted(kerja[c].astype(str).unique()))
    return X

def model_baru():
    return HistGradientBoostingClassifier(categorical_features="from_dtype", random_state=SEED)

def tstr(s):
    """Train on Synthetic, Test on Real (holdout), dibandingkan dengan Train on Real."""
    fitur = [c for c in train.columns if c != TARGET]
    uji_y = holdout[TARGET].astype(str)
    ba_s = balanced_accuracy_score(uji_y, model_baru().fit(ke_X(s, fitur), s[TARGET].astype(str)).predict(ke_X(holdout, fitur)))
    ba_r = balanced_accuracy_score(uji_y, model_baru().fit(ke_X(train, fitur), train[TARGET].astype(str)).predict(ke_X(holdout, fitur)))
    return ba_s, ba_r

_, TRTR = tstr(train)
print("TRTR (balanced accuracy, dilatih pada data asli):", round(TRTR, 3))
if TRTR < 0.55:
    print("CATATAN: TRTR ~ 0,5 -> TSTR tidak informatif; laporkan dan andalkan skor kualitas / ukuran utility lain.")
