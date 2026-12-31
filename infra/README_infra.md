# Infrastruktur Fase 2 (BAGIAN ANGGOTA 4)

Semua perintah dijalankan di PowerShell dari folder repo (tempat `docker-compose.yml`).

## 0. Tambahkan ke `.env` (baris baru, nilai acak; jangan commit)
```
KUNCI_DATA=<passphrase panjang untuk enkripsi data asli, BERBEDA dari semua kata sandi lain>
UPLOADER_USER=uploader
UPLOADER_PASSWORD=<min 8 karakter>
```
Pembangkit nilai acak: `-join ((48..57)+(65..90)+(97..122) | Get-Random -Count 32 | % {[char]$_})`
Simpan salinan `KUNCI_DATA` di tempat aman terpisah dari `.env`: kunci hilang = data asli tidak bisa dibaca.

## 1. Jalankan dengan override Fase 2
```
docker compose -f docker-compose.yml -f infra/docker-compose.fase2.yml config --quiet
docker compose -f docker-compose.yml -f infra/docker-compose.fase2.yml up -d
```
Jaringan Jupyter tidak diubah (zona_asli internal tidak punya internet untuk `pip install`); catat ini sebagai
risiko sisa di laporan. Jupyter sudah tidak memegang kredensial root MinIO.

## 2. Urutan kerja
| # | Perintah | Bukti untuk laporan |
|---|---|---|
| 1 | `.\infra\01_setup.ps1` | tabel terenkripsi, fungsi baca berlog, trigger log |
| 2 | `.\infra\02_muat_data_asli.ps1 -Berkas data_asli_Txx_hr.csv` | `baris_terenkripsi = jumlah baris CSV` |
| 3 | `.\infra\03_minio_akun_uploader.ps1` | daftar user + policy `uploader-rilis` |
| 4 | `python infra\04_rilis_minio.py hasil\rilis_v1_Txx.csv --jam 24` | URL kedaluwarsa + objek di bucket |
| 5 | `.\infra\05_uji_backup_restore.ps1` | COCOK, waktu backup, RTO |

## 3. Bukti enkripsi dan log (ambil tangkapan layar)
```
# isi tabel tidak terbaca (bytea acak):
docker compose exec postgres psql -U $env:PG_ADMIN_USER -d $env:PG_DB -c "SELECT id, left(encode(payload,'hex'),40) FROM asli.data_asli_terenkripsi LIMIT 3"
# log pembacaan data asli (terisi setelah notebook SUMBER=asli dijalankan):
docker compose exec postgres psql -U $env:PG_ADMIN_USER -d $env:PG_DB -c "SELECT waktu, pengguna, aksi, catatan FROM asli.log_akses ORDER BY id DESC LIMIT 10"
# log unduhan/unggahan rilis (audit MinIO):
docker compose exec audit-sink tail -n 5 /audit/minio_audit.jsonl
# analis tidak bisa SELECT langsung (harus gagal: permission denied):
docker compose exec -e PGPASSWORD=$env:PG_ANALIS_PASSWORD postgres psql -U analis -d $env:PG_DB -c "SELECT * FROM asli.data_asli_terenkripsi"
```

## 4. Yang perlu dijelaskan di laporan (pengelolaan kunci)
Siapa memegang `KUNCI_DATA`, di mana disimpan, apa yang terjadi bila hilang, dan cara rotasi:
`SELECT asli.rotasi_kunci('<lama>', '<baru>');` lalu ganti nilai di `.env` (siap dipakai pada insiden Fase 3).
Dump backup berisi payload terenkripsi, dan repositori restic terenkripsi lagi dengan `RESTIC_PASSWORD` (dua lapis).

## 5. Pencabutan akses mitra (persiapan Fase 3)
`mc admin user disable l mitra` lewat kontainer mc (pola sama dengan `03_minio_akun_uploader.ps1`), atau ubah `MITRA_PASSWORD`.

## Catatan jujur
Skrip di folder ini belum diuji di Docker laptop kalian oleh penyusunnya. Jalankan satu per satu, baca error, dan perbaiki.
