# Tubes-Kemdat
# Rilis Data Sintetis yang Aman — Tim T07 Rj-45

Repositori Tugas Besar Keamanan Data (CDK3CAB3), Telkom University, S1 Sains Data, Ganjil 2026/2027.

- **Kode tim:** T07 (Rj-45)
- **Domain:** HR Perusahaan, PT Sinar Karya Nusantara (fiktif)
- **Penerima rilis:** konsultan remunerasi
- **Kolom target TSTR:** `resign_12_bulan`

## Anggota

| Nama | NIM | Peran |
|---|---|---|
| Alfonsus Betta Anggara R. | 103052400002 | Data Analyst (data, profil, Gaussian Copula) |
| Vicki Abdillah | 103052400061 | Privacy Analyst (CTGAN, DP, SMOTE, analisis UU PDP) |
| Muhammad Azura Zakaria | 103052400091 | Security Analyst (evaluasi, gerbang rilis, ekspor rilis) |
| Arya Raj | 103052400019 | System Analyst (infrastruktur, containment, backup) |

## Ringkasan

Repositori ini memuat alur pembuatan dan perilisan data sintetis HR. Data asli dimuat ke PostgreSQL zona asli dalam bentuk terenkripsi. Generator dilatih hanya pada data latih, lalu rilis hanya boleh keluar setelah lolos gerbang privasi dan utilitas. Rilis diunggah ke bucket MinIO zona rilis dengan akses terbatas, dan backup dibuat dengan restic beserta uji restore.

Laporan lengkap (Fase 1–3 dan laporan akhir) dikumpulkan terpisah melalui LMS. README ini menjelaskan struktur repositori dan cara menjalankannya.

## Struktur Repositori

```
.
├── Alfonsus Betta Anggara R./   # kode Python anggota (Data Analyst)
├── Arya Raj/                    # kode Python anggota (System Analyst)
├── Muhammad Azura Zakaria/      # kode Python anggota (Security Analyst)
├── Vicki Abdillah/              # kode Python anggota (Privacy Analyst)
├── hasil/                       # ringkasan evaluasi untuk pengumpulan (agregat saja)
├── infra/                       # skrip infrastruktur (MinIO, akun, audit sink, backup)
├── fase2_hr.ipynb               # notebook Fase 2: generator, evaluasi, gerbang rilis v1
├── fase3_hr.ipynb               # notebook Fase 3: pemeriksaan data resmi, v1 dan v2
├── docker-compose.yml           # layanan dasar: PostgreSQL zona asli, MinIO, audit sink, Jupyter
├── docker-compose.fase2.yml     # konfigurasi Fase 2: bucket, akun, dan jalur backup
├── .gitignore
└── README.md
```

### Keterangan folder anggota

Setiap folder anggota berisi file `.py` hasil kerja masing-masing sebelum digabungkan menjadi notebook (`fase2_hr.ipynb` dan `fase3_hr.ipynb`). Folder ini juga menjadi catatan pembagian tugas dan riwayat commit per anggota, yang dipakai untuk penilaian kontribusi individu. Isi notebook merupakan hasil penggabungan dari file-file tersebut.

## Yang Tidak Ada di Repositori

Sesuai ketentuan KAK, repositori ini tidak memuat:

- data asli tim, termasuk data contoh atau salinannya
- berkas `.env`, kata sandi, atau kunci enkripsi
- model generator (`*.pkl`)
- dump database (`*.dump`) dan keluaran backup
- berkas rilis (`rilis_*.csv`) dan keluaran sintetis per kandidat (`sintetis_*.csv`)
- profil data dari data asli (`profil_*.csv`)

Berkas rilis yang dikumpulkan ke LMS (`rilis_v1_T07.csv`, `rilis_v2_T07.csv`) disimpan di luar repositori. Folder `hasil/` hanya memuat ringkasan agregat.

## Prasyarat

- Docker Desktop (Docker Compose v2)
- Python 3.11 atau lebih baru, dengan virtual environment
- PowerShell/Terminal VSCode (untuk skrip `.ps1` di `infra/`)
- Git

## Cara Menjalankan

1. **Clone repositori**
   ```bash
   git clone https://github.com/aryaraj18/Tubes-Kemdat.git
   cd Tubes-Kemdat
   ```

2. **Siapkan file `.env`** dengan kata sandi dan kunci sendiri. File ini tidak boleh di-commit.

3. **Jalankan layanan dasar**
   ```bash
   docker compose -f docker-compose.yml up -d
   docker compose -f docker-compose.yml ps
   ```

4. **Jalankan konfigurasi Fase 2**
   ```bash
   docker compose -f docker-compose.yml -f docker-compose.fase2.yml up -d
   ```

5. **Muat data asli ke zona asli.** Data resmi dimuat ke PostgreSQL dalam bentuk terenkripsi. Notebook menolak berjalan bila jumlah baris bukan 2.005 atau `nip` tidak unik.

6. **Jalankan notebook** di Jupyter (`http://127.0.0.1:8888`), berurutan dari `fase2_hr.ipynb` lalu `fase3_hr.ipynb`.

7. **Unggah rilis dan uji backup** melalui skrip di `infra/`. Presigned URL yang dihasilkan bersifat rahasia dan tidak boleh di-commit.

## Reproduksi Hasil

- Seed: `42` (split train/holdout 80/20 dan generator).
- Generator: Gaussian Copula (SDV, parameter bawaan), CTGAN (`epochs = 200`), DP-MST (SmartNoise, `preprocessor_eps = 0`, ε = 1 dan 5), SMOTE (`k_neighbors = 5`).
- Gerbang rilis: kualitas ≥ 0,70; rasio TSTR ≥ 0,50; exact match = 0; tidak ada rekaman langka yang identik atau nyaris identik (jarak < 0,05) terhadap seluruh data asli.

Data asli tidak ada di repositori, sehingga notebook hanya dapat dijalankan penuh oleh anggota yang memegang data resmi dan kuncinya.

## Keamanan

- Jangan commit `.env`, data asli, `*.pkl`, `*.dump`, atau keluaran backup. Pelanggaran ini dinilai sebagai insiden keamanan.
- Presigned URL berlaku sebagai kredensial. Jangan dibagikan melalui kanal terbuka.
- Model generator hanya disimpan di zona asli, tidak pernah di bucket rilis.
- PostgreSQL tidak dipublikasikan ke host. MinIO dan Jupyter hanya dapat diakses dari `127.0.0.1`.

## Deklarasi Penggunaan AI

Alat bantu AI (Claude, Gemini AI) dipakai untuk kerangka kode, skrip infrastruktur, dan draf dokumentasi. Setiap bagian diverifikasi dengan menjalankannya langsung di lingkungan Docker tim. Rincian ada di laporan akhir.
