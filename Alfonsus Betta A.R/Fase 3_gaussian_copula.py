"""ALFONSUS - generator Gaussian Copula."""
import time
from config import DIR_MODEL, JALANKAN, simpan_sintetis
from alfonsus_data import train
from utils_sintetis import latih, meta, samakan_tipe, sampel, sint, waktu

# [ALFONSUS] Gaussian Copula
if JALANKAN["gaussian_copula"]:
    from sdv.single_table import GaussianCopulaSynthesizer
    t0 = time.time()
    gc = latih(GaussianCopulaSynthesizer(meta), train)
    sint["gaussian_copula"] = samakan_tipe(sampel(gc, len(train)), train)
    waktu["gaussian_copula"] = round(time.time() - t0, 1)
    gc.save(str(DIR_MODEL / "gaussian_copula.pkl"))       # ASET SENSITIF: tetap di zona asli
    simpan_sintetis("gaussian_copula", sint["gaussian_copula"],
                    {"lib": "sdv.GaussianCopulaSynthesizer", "n": len(train), "detik": waktu["gaussian_copula"]})
    print(f"selesai {waktu['gaussian_copula']} dtk")
