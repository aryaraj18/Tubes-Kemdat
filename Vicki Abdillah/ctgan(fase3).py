"""VICKI - generator CTGAN."""
import time
from config import DIR_MODEL, EPOCHS, JALANKAN, simpan_sintetis
from alfonsus_data import train
from utils_sintetis import latih, meta, samakan_tipe, sampel, sint, waktu

# [VICKI] CTGAN
if JALANKAN["ctgan"]:
    from sdv.single_table import CTGANSynthesizer
    t0 = time.time()
    ct = latih(CTGANSynthesizer(meta, epochs=EPOCHS, verbose=True), train)
    sint["ctgan"] = samakan_tipe(sampel(ct, len(train)), train)
    waktu["ctgan"] = round(time.time() - t0, 1)
    ct.save(str(DIR_MODEL / "ctgan.pkl"))
    simpan_sintetis("ctgan", sint["ctgan"], {"lib": "sdv.CTGANSynthesizer", "epochs": EPOCHS, "n": len(train), "detik": waktu["ctgan"]})
    print(f"epochs={EPOCHS} selesai {waktu['ctgan']} dtk")
