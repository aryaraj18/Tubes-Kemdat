# ===========================================================================
#  BAGIAN ANGGOTA 4  --  muat data asli tim ke Postgres (terenkripsi)
#  Taruh CSV di folder data\ (di-.gitignore), lalu:
#     .\infra\02_muat_data_asli.ps1 -Berkas data_asli_T03_hr.csv
# ===========================================================================
param([Parameter(Mandatory=$true)][string]$Berkas)
. "$PSScriptRoot\_env.ps1"
if (-not (Test-Path "$PSScriptRoot\..\data\$Berkas")) { throw "data\$Berkas tidak ditemukan" }
$sql = (Get-Content "$PSScriptRoot\02_muat_data_asli.sql" -Raw) -replace '__BERKAS__', $Berkas
# KUNCI_DATA diteruskan ke kontainer lewat environment
$sql | docker compose exec -T -e "KUNCI_DATA=$env:KUNCI_DATA" postgres psql -v ON_ERROR_STOP=1 -U $env:PG_ADMIN_USER -d $env:PG_DB -f -
