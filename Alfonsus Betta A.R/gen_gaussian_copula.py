"""
==========================================================================
 Alfonsus Betta A.R  --  Generator Gaussian Copula (SDV)
==========================================================================
 bangkitkan(ctx) -> {"gaussian_copula": DataFrame sintetis}
"""
import time
import config as cfg
from data_io import samakan_tipe
from sdv_util import latih, sampel, simpan_model


def bangkitkan(ctx, n=None):
    from sdv.single_table import GaussianCopulaSynthesizer
    n = n or len(ctx.train)
    t0 = time.time()
    gc = latih(GaussianCopulaSynthesizer(ctx.meta), ctx.train)
    s = samakan_tipe(sampel(gc, n), ctx.train)
    ctx.waktu["gaussian_copula"] = round(time.time() - t0, 1)
    simpan_model(gc, "gaussian_copula")
    print(f"[gaussian_copula] selesai {ctx.waktu['gaussian_copula']} dtk")
    return {"gaussian_copula": s}
