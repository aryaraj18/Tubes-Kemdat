-- ===========================================================================
--  BAGIAN ANGGOTA 4  --  Zona asli: tabel terenkripsi, log akses, hak peran
--  Dijalankan SEKALI sebagai admin:  .\infra\01_setup.ps1
--  (ASCII saja, supaya aman dibaca PowerShell)
-- ===========================================================================
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- 1) Penyimpanan data asli: satu baris = satu karyawan, SELURUH isi baris dienkripsi (pgp_sym_encrypt, AES).
--    Kunci TIDAK disimpan di database; dikirim per panggilan dari environment (KUNCI_DATA).
CREATE TABLE IF NOT EXISTS asli.data_asli_terenkripsi (
    id      bigserial PRIMARY KEY,
    payload bytea NOT NULL
);

-- 2) Peran analis TIDAK boleh SELECT langsung (starter memberi SELECT otomatis lewat default privileges)
REVOKE ALL ON asli.data_asli_terenkripsi FROM analis;
REVOKE ALL ON asli.log_akses FROM analis;

-- 3) Satu-satunya pintu baca: fungsi SECURITY DEFINER yang mendekripsi DAN mencatat ke log
CREATE OR REPLACE FUNCTION asli.baca_data_asli(p_kunci text)
RETURNS SETOF jsonb
LANGUAGE plpgsql SECURITY DEFINER SET search_path = asli, public AS $fn$
BEGIN
    INSERT INTO asli.log_akses(pengguna, aksi, catatan)
    VALUES (session_user, 'BACA_DATA_ASLI',
            'jumlah baris=' || (SELECT count(*) FROM asli.data_asli_terenkripsi));
    RETURN QUERY SELECT pgp_sym_decrypt(payload, p_kunci)::jsonb FROM asli.data_asli_terenkripsi ORDER BY id;
END
$fn$;
REVOKE ALL ON FUNCTION asli.baca_data_asli(text) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION asli.baca_data_asli(text) TO analis;
GRANT USAGE ON SCHEMA asli TO analis;

-- 4) Log akses tidak boleh diubah/dihapus oleh siapa pun lewat UPDATE/DELETE (hanya INSERT oleh fungsi)
CREATE OR REPLACE FUNCTION asli.tolak_ubah_log() RETURNS trigger LANGUAGE plpgsql AS $t$
BEGIN RAISE EXCEPTION 'asli.log_akses hanya boleh di-INSERT'; END $t$;
DROP TRIGGER IF EXISTS trg_log_immutable ON asli.log_akses;
CREATE TRIGGER trg_log_immutable BEFORE UPDATE OR DELETE ON asli.log_akses
    FOR EACH ROW EXECUTE FUNCTION asli.tolak_ubah_log();

-- 5) Rotasi kunci (dipakai saat insiden Fase 3): enkripsi ulang seluruh payload dengan kunci baru
CREATE OR REPLACE FUNCTION asli.rotasi_kunci(p_lama text, p_baru text) RETURNS bigint
LANGUAGE plpgsql SECURITY DEFINER SET search_path = asli, public AS $r$
DECLARE n bigint;
BEGIN
    UPDATE asli.data_asli_terenkripsi
       SET payload = pgp_sym_encrypt(pgp_sym_decrypt(payload, p_lama), p_baru);
    GET DIAGNOSTICS n = ROW_COUNT;
    INSERT INTO asli.log_akses(pengguna, aksi, catatan) VALUES (session_user, 'ROTASI_KUNCI', 'baris=' || n);
    RETURN n;
END $r$;
REVOKE ALL ON FUNCTION asli.rotasi_kunci(text, text) FROM PUBLIC;
