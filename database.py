"""Koneksi dan skema SQLite. Tidak berisi data contoh otomatis."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / 'data' / 'furniture.db'

SKEMA = """
CREATE TABLE IF NOT EXISTS furniture (
    kode TEXT PRIMARY KEY,
    nama TEXT NOT NULL,
    kategori TEXT NOT NULL,
    harga INTEGER NOT NULL CHECK(harga > 0),
    aktif INTEGER NOT NULL DEFAULT 1 CHECK(aktif IN (0, 1))
);
CREATE TABLE IF NOT EXISTS inventory (
    kode_furniture TEXT PRIMARY KEY REFERENCES furniture(kode),
    stok INTEGER NOT NULL DEFAULT 0 CHECK(stok >= 0)
);
CREATE TABLE IF NOT EXISTS penjualan (
    nomor TEXT PRIMARY KEY,
    tanggal TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status = 'LUNAS'),
    total INTEGER NOT NULL CHECK(total > 0),
    metode TEXT NOT NULL CHECK(metode IN ('TUNAI', 'TRANSFER')),
    nominal INTEGER NOT NULL CHECK(nominal >= total),
    kembalian INTEGER NOT NULL CHECK(kembalian = nominal - total),
    referensi TEXT,
    CHECK(metode != 'TRANSFER' OR
          nominal = total)
);
CREATE TABLE IF NOT EXISTS item_penjualan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nomor_penjualan TEXT NOT NULL REFERENCES penjualan(nomor),
    kode_furniture TEXT NOT NULL,
    nama_furniture TEXT NOT NULL,
    harga_satuan INTEGER NOT NULL CHECK(harga_satuan > 0),
    jumlah INTEGER NOT NULL CHECK(jumlah > 0),
    UNIQUE(nomor_penjualan, kode_furniture)
);
CREATE TABLE IF NOT EXISTS mutasi_stok (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    kode_furniture TEXT NOT NULL,
    tanggal TEXT NOT NULL,
    jenis TEXT NOT NULL CHECK(jenis IN ('MASUK', 'RUSAK', 'PENJUALAN')),
    jumlah INTEGER NOT NULL CHECK(jumlah > 0),
    keterangan TEXT NOT NULL,
    nomor_penjualan TEXT REFERENCES penjualan(nomor),
    CHECK((jenis = 'PENJUALAN' AND nomor_penjualan IS NOT NULL) OR
          (jenis IN ('MASUK', 'RUSAK') AND nomor_penjualan IS NULL))
);
CREATE INDEX IF NOT EXISTS idx_mutasi_produk ON mutasi_stok(kode_furniture, id);
CREATE INDEX IF NOT EXISTS idx_item_produk ON item_penjualan(kode_furniture);
"""


def buka_koneksi(path=DB_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    return conn


def siapkan_skema(conn):
    conn.executescript(SKEMA)
    _migrasikan_transfer_tanpa_referensi(conn)
    _migrasikan_riwayat_produk(conn)


def _migrasikan_transfer_tanpa_referensi(conn):
    """Longgarkan constraint lama tanpa membuang transaksi/referensi historis."""
    definisi = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'penjualan'"
    ).fetchone()[0]
    if 'referensi is not null' not in definisi.lower():
        return

    # SQLite memerlukan rebuild tabel untuk mengubah CHECK constraint.
    # Nonaktifkan FK di luar transaksi; aktifkan kembali setelah commit/rollback.
    foreign_keys = conn.execute('PRAGMA foreign_keys').fetchone()[0]
    conn.execute('PRAGMA foreign_keys = OFF')
    try:
        with conn:
            conn.execute('BEGIN IMMEDIATE')
            objek_tambahan = conn.execute(
                "SELECT sql FROM sqlite_master WHERE tbl_name = 'penjualan' "
                "AND type IN ('index', 'trigger') AND sql IS NOT NULL"
            ).fetchall()
            conn.execute("""
                CREATE TABLE penjualan_migrasi (
                    nomor TEXT PRIMARY KEY,
                    tanggal TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status = 'LUNAS'),
                    total INTEGER NOT NULL CHECK(total > 0),
                    metode TEXT NOT NULL CHECK(metode IN ('TUNAI', 'TRANSFER')),
                    nominal INTEGER NOT NULL CHECK(nominal >= total),
                    kembalian INTEGER NOT NULL CHECK(kembalian = nominal - total),
                    referensi TEXT,
                    CHECK(metode != 'TRANSFER' OR nominal = total)
                )
            """)
            conn.execute(
                'INSERT INTO penjualan_migrasi '
                '(nomor, tanggal, status, total, metode, nominal, kembalian, referensi) '
                'SELECT nomor, tanggal, status, total, metode, nominal, kembalian, referensi '
                'FROM penjualan'
            )
            conn.execute('DROP TABLE penjualan')
            conn.execute('ALTER TABLE penjualan_migrasi RENAME TO penjualan')
            for objek in objek_tambahan:
                conn.execute(objek[0])
            if conn.execute('PRAGMA foreign_key_check').fetchone() is not None:
                raise sqlite3.IntegrityError('Relasi database tidak valid; migrasi dibatalkan.')
    finally:
        conn.execute('PRAGMA foreign_keys = ON' if foreign_keys else 'PRAGMA foreign_keys = OFF')



def _migrasikan_riwayat_produk(conn):
    """Kode pada riwayat adalah snapshot, bukan FK ke produk yang bisa dihapus.

    Relasi ke penjualan tetap dipertahankan. Hanya FK produk pada kedua tabel
    riwayat yang dilepas; isi baris, ID, indeks, dan trigger lama dipertahankan.
    """
    tabel_lama = []
    for nama in ('item_penjualan', 'mutasi_stok'):
        relasi = conn.execute('PRAGMA foreign_key_list(' + nama + ')').fetchall()
        if any(baris[2] == 'furniture' for baris in relasi):
            tabel_lama.append(nama)
    if not tabel_lama:
        return

    # Nama tabel berasal dari daftar tetap di atas, bukan input pengguna.
    with conn:
        conn.execute('BEGIN IMMEDIATE')
        for nama in tabel_lama:
            sementara = nama + '_migrasi'
            awal = SKEMA.index('CREATE TABLE IF NOT EXISTS ' + nama + ' (')
            akhir = SKEMA.index(';', awal)
            definisi = SKEMA[awal:akhir].replace(
                'CREATE TABLE IF NOT EXISTS ' + nama,
                'CREATE TABLE ' + sementara,
                1,
            )
            objek_tambahan = conn.execute(
                'SELECT sql FROM sqlite_master WHERE tbl_name = ? '
                "AND type IN ('index', 'trigger') AND sql IS NOT NULL",
                (nama,),
            ).fetchall()
            urutan = conn.execute(
                'SELECT seq FROM sqlite_sequence WHERE name = ?', (nama,)
            ).fetchone()
            conn.execute(definisi)
            conn.execute('INSERT INTO ' + sementara + ' SELECT * FROM ' + nama)
            conn.execute('DROP TABLE ' + nama)
            conn.execute('ALTER TABLE ' + sementara + ' RENAME TO ' + nama)
            if urutan is not None:
                conn.execute('DELETE FROM sqlite_sequence WHERE name = ?', (nama,))
                conn.execute(
                    'INSERT INTO sqlite_sequence (name, seq) VALUES (?, ?)',
                    (nama, urutan[0]),
                )
            for objek in objek_tambahan:
                conn.execute(objek[0])
        if conn.execute('PRAGMA foreign_key_check').fetchone() is not None:
            raise sqlite3.IntegrityError('Relasi riwayat tidak valid; migrasi dibatalkan.')
