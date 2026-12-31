"""AZURA - gerbang rilis, pemilihan kandidat, ekspor rilis v2."""
import hashlib
import pandas as pd
from config import DIR_HASIL, TIM, catat_parameter
from utils_sintetis import sint
from azura_tabel_kurva import tabel
from alfonsus_azura_uji_v1 import baris_v1

# [AZURA] Gerbang rilis dan usulan kandidat
MIN_KUALITAS, MIN_RASIO_TSTR = 0.70, 0.50

def gerbang_rilis(baris, cek):
    alasan = []
    q = baris.get("kualitas_sdmetrics")
    if q != q or q < MIN_KUALITAS: alasan.append(f"kualitas {q} < {MIN_KUALITAS} (atau tidak terhitung)")
    if baris["rasio_TSTR"] < MIN_RASIO_TSTR: alasan.append(f"rasio TSTR {baris['rasio_TSTR']} < {MIN_RASIO_TSTR}")
    if baris["exact_match"] > 0: alasan.append(f"exact match {baris['exact_match']} > 0")
    if cek["n_identik"] > 0 or cek["n_nyaris_identik"] > 0:
        alasan.append(f"rekaman langka bocor: identik={cek['n_identik']}, nyaris identik={cek['n_nyaris_identik']}")
    return len(alasan) == 0, alasan

def _cek_dari_baris(r):
    return {"n_berisiko": r["langka_berisiko"], "n_identik": r["langka_identik"], "n_nyaris_identik": r["langka_nyaris_identik"]}

ringkas = []
for _, r in tabel.iterrows():
    ok, alasan = gerbang_rilis(r.to_dict(), _cek_dari_baris(r))
    ringkas.append({"generator": r.generator, "lolos_gerbang": ok, "alasan_gagal": "; ".join(alasan)})
ringkasan_gerbang = pd.DataFrame(ringkas)
print(ringkasan_gerbang.to_string(index=False))

pool = ringkasan_gerbang[ringkasan_gerbang.lolos_gerbang & (ringkasan_gerbang.generator != "smote")]
pool = pool.merge(tabel[["generator", "MIA_AUC", "MIA_AUC_sd", "kualitas_sdmetrics", "TSTR_bal_acc"]], on="generator")
USULAN = None
if len(pool):
    pool["perkiraan_skor_ketahanan"] = (5 * ((0.80 - pool.MIA_AUC) / 0.30).clip(0, 1)).round(2)
    terbaik = pool.perkiraan_skor_ketahanan.max()
    USULAN = pool[pool.perkiraan_skor_ketahanan >= terbaik - 0.25].sort_values("kualitas_sdmetrics", ascending=False).iloc[0].generator
    print(pool.sort_values("perkiraan_skor_ketahanan", ascending=False).to_string(index=False))
    print("USULAN kandidat v2:", USULAN)
else:
    print("Tidak ada kandidat yang lolos gerbang. Jangan merilis; perbaiki generator (mis. epsilon lebih kecil, gabungkan kategori langka).")


# [AZURA] Pilih kandidat (isi manual setelah membaca tabel dan kurva; None = pakai USULAN)
KANDIDAT = None          # mis. "dp_mst_eps5.0"
if KANDIDAT is None:
    KANDIDAT = USULAN
lolos = False
if KANDIDAT:
    s_rilis = sint[KANDIDAT]
    r = tabel[tabel.generator == KANDIDAT].iloc[0]
    lolos, alasan = gerbang_rilis(r.to_dict(), _cek_dari_baris(r))
    print("KANDIDAT:", KANDIDAT, "| GERBANG RILIS:", "LOLOS" if lolos else "GAGAL", alasan)
    catat_parameter("kandidat_rilis_v2", {"generator": KANDIDAT, "lolos_gerbang": lolos})


# [AZURA] Ekspor rilis_v2 dan ringkasan evaluasi (hanya bila lolos gerbang)
if KANDIDAT and lolos:
    assert not set(["nip", "nama"]) & set(s_rilis.columns), "kolom D tidak boleh ada di rilis"
    out = DIR_HASIL / f"rilis_v2_{TIM}.csv"
    s_rilis.to_csv(out, index=False)
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    print("rilis ditulis:", out, s_rilis.shape, "| sha256:", sha[:16], "...")
    catat_parameter("rilis_v2", {"berkas": out.name, "baris": int(len(s_rilis)), "kolom": list(s_rilis.columns), "sha256": sha})

    ringkasan_v2 = tabel[tabel.generator == KANDIDAT].copy().assign(peran="rilis_v2")
    if baris_v1 is not None:
        ringkasan_v2 = pd.concat([pd.DataFrame([baris_v1]).assign(peran="v1_lama_vs_data_resmi"), ringkasan_v2], ignore_index=True)
    ringkasan_v2.to_csv(DIR_HASIL / f"ringkasan_evaluasi_v2_{TIM}.csv", index=False)
    print(ringkasan_v2.to_string(index=False))
else:
    print("Belum ada rilis: pilih KANDIDAT yang lolos gerbang.")
