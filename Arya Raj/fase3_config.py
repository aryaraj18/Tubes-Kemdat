"""BERSAMA - konfigurasi dan fungsi pembantu."""


# [BERSAMA] Konfigurasi Fase 3
import os, time, json, warnings, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
warnings.filterwarnings("ignore")

DOMAIN = "hr"
TIM = "T07"                  # kode tim resmi dari dosen
SUMBER = "asli"              # data asli resmi T07 (PostgreSQL zona asli, hanya di kontainer lab)
SEED = 42
EPOCHS = 200                 # CTGAN
EPS_LIST = [1.0, 5.0]        # DP: minimal 2 nilai epsilon
DP_ALGO = "mst"
JALANKAN = {"gaussian_copula": True, "ctgan": True, "dp": True, "smote": True}
N_SEED_MIA = (42, 1, 2, 3, 4)

KONFIG = {
    "akademik":  {"id": ["nim", "nama"],                   "target": "status_akademik"},
    "bansos":    {"id": ["nik", "nama_kepala_keluarga"],   "target": "penerima_bantuan"},
    "hr":        {"id": ["nip", "nama"],                   "target": "resign_12_bulan"},
    "mobilitas": {"id": ["id_responden", "no_hp"],         "target": "moda"},
}
TARGET = KONFIG[DOMAIN]["target"]
rng = np.random.default_rng(SEED)

BASE = Path("/home/jovyan/work") if Path("/home/jovyan/work").exists() else Path.cwd()
DIR_HASIL = BASE / "hasil"; DIR_MODEL = BASE / "model"; DIR_ARSIP = DIR_HASIL / "arsip_T04"
for d_ in (DIR_HASIL, DIR_MODEL, DIR_ARSIP): d_.mkdir(exist_ok=True)
# Letakkan berkas Fase 2 (rilis_v1_T04.csv dan *_T04.*) di DIR_ARSIP supaya tidak tercampur.

PARAMETER = {"tim": TIM, "domain": DOMAIN, "sumber": SUMBER, "seed": SEED, "fase": 3}

def catat_parameter(kunci, nilai):
    PARAMETER[kunci] = nilai
    (DIR_HASIL / f"parameter_{TIM}.json").write_text(json.dumps(PARAMETER, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

def simpan_sintetis(nama, s, params):
    """Simpan data sintetis satu metode + parameternya. Berkas sintetis_*.csv di-.gitignore (turunan data asli)."""
    s.to_csv(DIR_HASIL / f"sintetis_{nama}_{TIM}.csv", index=False)
    catat_parameter(f"generator.{nama}", params)

def tampil(d, n=5):
    """Data asli: hanya ukuran (jangan membocorkan baris di output notebook)."""
    if SUMBER == "asli": print("(data asli) ukuran:", d.shape)
    else:
        from IPython.display import display; display(d.head(n))
