# ===========================================================================
#  BAGIAN ANGGOTA 4  --  backup (pg_dump -> restic) + UJI RESTORE + hitung RPO/RTO
#  Jalankan:  .\infra\05_uji_backup_restore.ps1
#  Bukti untuk laporan: tangkapan layar keluaran skrip ini (jumlah baris + checksum sama, waktu).
# ===========================================================================
. "$PSScriptRoot\_env.ps1"
$ErrorActionPreference = "Stop"
$q = { param($sql, $db) docker compose exec -T postgres psql -U $env:PG_ADMIN_USER -d $db -At -c $sql }
$sumber = "SELECT count(*) || ' | ' || coalesce(md5(string_agg(md5(payload::text), '' ORDER BY id)),'-') FROM asli.data_asli_terenkripsi"

Write-Host "== 1. Baseline di database sumber"
$awal = & $q $sumber $env:PG_DB; Write-Host "   sumber : $awal"

$t0 = Get-Date
Write-Host "== 2. pg_dump ke volume dumps (dump berisi payload TERENKRIPSI)"
docker compose --profile backup run --rm pgdump
Write-Host "== 3. restic backup (terenkripsi) ke bucket backup"
docker compose --profile backup run --rm restic-backup
$tBackup = (Get-Date) - $t0

Write-Host "== 4. Simulasi bencana: pulihkan snapshot terakhir ke backup\restore"
$t1 = Get-Date
New-Item -ItemType Directory -Force "$PSScriptRoot\..\backup\restore" | Out-Null
docker compose --profile backup run --rm restic-restore
$dump = Get-ChildItem "$PSScriptRoot\..\backup\restore" -Recurse -Filter *.dump | Sort-Object LastWriteTime | Select-Object -Last 1
if (-not $dump) { throw "berkas .dump hasil restore tidak ditemukan" }

Write-Host "== 5. Restore ke database baru uji_restore dan bandingkan"
docker compose exec -T postgres psql -U $env:PG_ADMIN_USER -d $env:PG_DB -c "DROP DATABASE IF EXISTS uji_restore" -c "CREATE DATABASE uji_restore"
docker compose cp $dump.FullName postgres:/tmp/uji.dump
docker compose exec -T postgres pg_restore -U $env:PG_ADMIN_USER -d uji_restore --no-owner /tmp/uji.dump
$akhir = & $q $sumber "uji_restore"
$tRestore = (Get-Date) - $t1

Write-Host ""
Write-Host "sumber         : $awal"
Write-Host "setelah restore: $akhir"
if ($awal -eq $akhir) { Write-Host "HASIL: COCOK (jumlah baris dan checksum sama)" -ForegroundColor Green } else { Write-Host "HASIL: TIDAK COCOK" -ForegroundColor Red }
Write-Host ("Waktu backup  (dump + restic) : {0:N0} detik" -f $tBackup.TotalSeconds)
Write-Host ("RTO terukur   (restore+verifikasi): {0:N0} detik" -f $tRestore.TotalSeconds)
Write-Host "RPO = selang antar backup yang Anda jadwalkan (mis. harian = 24 jam); tulis klaimnya di laporan."
docker compose exec -T postgres psql -U $env:PG_ADMIN_USER -d $env:PG_DB -c "DROP DATABASE IF EXISTS uji_restore"
