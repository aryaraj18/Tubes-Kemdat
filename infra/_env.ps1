# ===========================================================================
#  BAGIAN ANGGOTA 4  --  pembantu: muat .env ke environment PowerShell
#  Pakai:  . .\infra\_env.ps1     (titik + spasi di depan = dot-source)
# ===========================================================================
Get-Content (Join-Path $PSScriptRoot "..\.env") | ForEach-Object {
    if ($_ -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        [Environment]::SetEnvironmentVariable($Matches[1], $Matches[2].Trim(), "Process")
    }
}
if (-not $env:KUNCI_DATA) { Write-Warning "KUNCI_DATA belum ada di .env (lihat infra/README_infra.md)" }
