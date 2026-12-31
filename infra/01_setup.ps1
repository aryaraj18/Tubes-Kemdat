# ===========================================================================
#  BAGIAN ANGGOTA 4  --  jalankan setup enkripsi + log di Postgres zona asli
#  Jalankan dari folder repo:  .\infra\01_setup.ps1
# ===========================================================================
. "$PSScriptRoot\_env.ps1"
Get-Content "$PSScriptRoot\01_setup_enkripsi_log.sql" -Raw |
    docker compose exec -T postgres psql -v ON_ERROR_STOP=1 -U $env:PG_ADMIN_USER -d $env:PG_DB -f -
