-- ===========================================================================
--  BAGIAN ANGGOTA 4  --  muat CSV data asli -> tabel terenkripsi (placeholder __BERKAS__ diganti skrip .ps1)
-- ===========================================================================
\set kunci `echo "$KUNCI_DATA"`
BEGIN;
CREATE TEMP TABLE stg (
    nip text, nama text, jenis_kelamin text, umur numeric, pendidikan text, departemen text,
    level_jabatan text, kota_kantor text, masa_kerja_tahun numeric, status_kontrak text,
    gaji_pokok numeric, tunjangan numeric, skor_kinerja numeric, hari_sakit_setahun numeric,
    resign_12_bulan text
) ON COMMIT DROP;
\copy stg FROM '/data/__BERKAS__' CSV HEADER
INSERT INTO asli.data_asli_terenkripsi(payload)
    SELECT pgp_sym_encrypt(to_jsonb(stg)::text, :'kunci') FROM stg;
INSERT INTO asli.log_akses(pengguna, aksi, catatan)
    SELECT session_user, 'MUAT_DATA_ASLI', 'berkas=__BERKAS__ baris=' || count(*) FROM asli.data_asli_terenkripsi;
COMMIT;
SELECT count(*) AS baris_terenkripsi FROM asli.data_asli_terenkripsi;
