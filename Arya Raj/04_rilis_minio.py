"""
==========================================================================
 Arya Raj  --  unggah rilis ke bucket zona rilis + presigned URL berbatas waktu
==========================================================================
 Dijalankan dari HOST (butuh:  pip install minio ; MinIO terbuka di 127.0.0.1:9000):
     python infra/04_rilis_minio.py hasil/rilis_v1_T03.csv --jam 24
 Memakai akun UPLOADER (hanya PutObject/ListBucket), BUKAN akun root. Kredensial dibaca dari .env.
 Penjaga: hanya berkas rilis_*.csv; menolak .pkl / .env / data_asli*.
"""
import argparse, sys
from datetime import timedelta
from pathlib import Path



def baca_env(path):
    d = {}
    for baris in Path(path).read_text(encoding="utf-8").splitlines():
        if "=" in baris and not baris.lstrip().startswith("#"):
            k, v = baris.split("=", 1); d[k.strip()] = v.strip()
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("berkas"); ap.add_argument("--jam", type=int, default=24)
    ap.add_argument("--endpoint", default="127.0.0.1:9000")
    a = ap.parse_args()
    p = Path(a.berkas)
    if not (p.name.startswith("rilis_") and p.suffix == ".csv"):
        sys.exit("DITOLAK: hanya berkas rilis_*.csv yang boleh masuk zona rilis (bukan model, data asli, atau .env)")
    env = baca_env(Path(__file__).resolve().parents[1] / ".env")
    from minio import Minio
    mc = Minio(
        a.endpoint,
        env["UPLOADER_USER"],
        env["UPLOADER_PASSWORD"],
        secure=False,
        region="us-east-1",
    )
    bucket = env["BUCKET_RILIS"]
    mc.fput_object(bucket, p.name, str(p), content_type="text/csv")

    # Pakai akun mitra (read-only) untuk presigned URL jika tersedia di .env
    if "MITRA_USER" in env and "MITRA_PASSWORD" in env:
        mc_baca = Minio(
            a.endpoint,
            env["MITRA_USER"],
            env["MITRA_PASSWORD"],
            secure=False,
            region="us-east-1",
        )
        url = mc_baca.presigned_get_object(bucket, p.name, expires=timedelta(hours=a.jam))
    else:
        url = mc.presigned_get_object(bucket, p.name, expires=timedelta(hours=a.jam))

    print(f"terunggah: {bucket}/{p.name}")
    print(f"presigned URL (berlaku {a.jam} jam) -- perlakukan seperti kredensial, jangan commit:\n{url}")


if __name__ == "__main__":
    main()
