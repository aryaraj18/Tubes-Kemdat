# ===========================================================================
#  BAGIAN ANGGOTA 4  --  akun khusus unggah rilis (least privilege)
#  Syarat: tambah UPLOADER_USER dan UPLOADER_PASSWORD (>= 8 karakter, huruf/angka) di .env
#  Jalankan:  .\infra\03_minio_akun_uploader.ps1
# ===========================================================================
. "$PSScriptRoot\_env.ps1"
$img = "scnd/mc-mirror:RELEASE.2025-02-04T04-57-50Z"      # sama dengan image minio-init
$b = $env:BUCKET_RILIS
$kebijakan = '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":["s3:PutObject","s3:ListBucket"],"Resource":["arn:aws:s3:::' + $b + '","arn:aws:s3:::' + $b + '/*"]}]}'
$berkas = Join-Path $env:TEMP "uploader-rilis.json"
Set-Content -Path $berkas -Value $kebijakan -Encoding ascii
# perintah di dalam kontainer tanpa tanda kutip ganda (kata sandi hanya huruf/angka)
$cmd = 'mc alias set l http://minio:9000 $MINIO_ROOT_USER $MINIO_ROOT_PASSWORD && (mc admin policy create l uploader-rilis /tmp/uploader.json || true) && (mc admin user add l $UPLOADER_USER $UPLOADER_PASSWORD || true) && mc admin policy attach l uploader-rilis --user $UPLOADER_USER ; mc admin user list l'
docker run --rm --network tubes-kd_zona_rilis `
    -v "${berkas}:/tmp/uploader.json:ro" `
    -e "MINIO_ROOT_USER=$env:MINIO_ROOT_USER" -e "MINIO_ROOT_PASSWORD=$env:MINIO_ROOT_PASSWORD" `
    -e "UPLOADER_USER=$env:UPLOADER_USER" -e "UPLOADER_PASSWORD=$env:UPLOADER_PASSWORD" `
    --entrypoint sh $img -c $cmd
Remove-Item $berkas
