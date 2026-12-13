"""
==========================================================================
 BAGIAN Vicki Abdillah  --  Generator CTGAN (SDV)
==========================================================================
 bangkitkan(ctx) -> {"ctgan": DataFrame sintetis}
"""
import time
import config as cfg
from data_io import samakan_tipe
from sdv_util import latih, sampel, simpan_model


def bangkitkan(ctx, n=None, epochs=None):
    from sdv.single_table import CTGANSynthesizer
    n = n or len(ctx.train)
    epochs = epochs or cfg.EPOCHS_CTGAN
    t0 = time.time()
    ct = latih(CTGANSynthesizer(ctx.meta, epochs=epochs, verbose=True), ctx.train)
    s = samakan_tipe(sampel(ct, n), ctx.train)
    ctx.waktu["ctgan"] = round(time.time() - t0, 1)
    simpan_model(ct, "ctgan")
    print(f"[ctgan] epochs={epochs} selesai {ctx.waktu['ctgan']} dtk")
    return {"ctgan": s}
