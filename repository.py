"""Seluruh SQL aplikasi. Commit/rollback dikendalikan POSService."""

import sqlite3

from exceptions import BarangTidakDitemukanError, KodeDuplikatError, ValidasiError
from models import Furniture, Inventory


class FurnitureRepository:
    def __init__(self, koneksi):
        self._koneksi = koneksi

    def tambah(self, furniture):
        try:
            self._koneksi.execute(
                'INSERT INTO furniture (kode, nama, kategori, harga, aktif) VALUES (?, ?, ?, ?, ?)',
                (furniture.kode, furniture.nama, furniture.kategori, furniture.harga, int(furniture.aktif)))
        except sqlite3.IntegrityError as error:
            if self._koneksi.execute('SELECT 1 FROM furniture WHERE kode = ?', (furniture.kode,)).fetchone():
                raise KodeDuplikatError(f'Kode {furniture.kode} sudah digunakan.') from error
            raise

    def semua(self, termasuk_nonaktif=False):
        rows = self._koneksi.execute(
            'SELECT * FROM furniture WHERE aktif = 1 OR ? = 1 ORDER BY kode',
            (int(termasuk_nonaktif),)).fetchall()
        return [Furniture(**dict(row)) for row in rows]

    def cari(self, kode):
        row = self._koneksi.execute('SELECT * FROM furniture WHERE kode = ?', (kode,)).fetchone()
        if row is None:
            raise BarangTidakDitemukanError(f'Produk {kode} tidak ditemukan.')
        return Furniture(**dict(row))

    def ubah(self, furniture):
        self._koneksi.execute(
            'UPDATE furniture SET nama = ?, kategori = ?, harga = ?, aktif = ? WHERE kode = ?',
            (furniture.nama, furniture.kategori, furniture.harga, int(furniture.aktif), furniture.kode))

    def memiliki_riwayat(self, kode):
        return self._koneksi.execute(
            'SELECT 1 FROM mutasi_stok WHERE kode_furniture = ? '
            'UNION ALL SELECT 1 FROM item_penjualan WHERE kode_furniture = ? LIMIT 1',
            (kode, kode)).fetchone() is not None

    def hapus(self, kode):
        self._koneksi.execute('DELETE FROM furniture WHERE kode = ?', (kode,))


class InventoryRepository:
    def __init__(self, koneksi):
        self._koneksi = koneksi

    def tambah(self, inventory):
        self._koneksi.execute('INSERT INTO inventory (kode_furniture, stok) VALUES (?, ?)',
                              (inventory.kode_furniture, inventory.stok))

    def cari(self, kode):
        row = self._koneksi.execute('SELECT * FROM inventory WHERE kode_furniture = ?', (kode,)).fetchone()
        if row is None:
            raise BarangTidakDitemukanError(f'Inventory {kode} tidak ditemukan.')
        return Inventory(**dict(row))

    def semua(self):
        rows = self._koneksi.execute(
            'SELECT f.kode, f.nama, f.aktif, i.stok FROM inventory i '
            'JOIN furniture f ON f.kode = i.kode_furniture ORDER BY f.kode').fetchall()
        return [dict(row) for row in rows]

    def ubah(self, inventory):
        self._koneksi.execute('UPDATE inventory SET stok = ? WHERE kode_furniture = ?',
                              (inventory.stok, inventory.kode_furniture))

    def hapus(self, kode):
        self._koneksi.execute('DELETE FROM inventory WHERE kode_furniture = ?', (kode,))

    def catat_mutasi(self, mutasi):
        self._koneksi.execute(
            'INSERT INTO mutasi_stok '
            '(kode_furniture, tanggal, jenis, jumlah, keterangan, nomor_penjualan) '
            'VALUES (?, ?, ?, ?, ?, ?)',
            (mutasi['kode_furniture'], mutasi['tanggal'], mutasi['jenis'],
             mutasi['jumlah'], mutasi['keterangan'], mutasi.get('nomor_penjualan')))

    def riwayat_mutasi(self, kode=None):
        rows = self._koneksi.execute(
            'SELECT * FROM mutasi_stok WHERE ? IS NULL OR kode_furniture = ? ORDER BY id DESC',
            (kode, kode)).fetchall()
        return [dict(row) for row in rows]


class PenjualanRepository:
    def __init__(self, koneksi):
        self._koneksi = koneksi

    def simpan(self, penjualan, pembayaran, kembalian):
        self._koneksi.execute(
            'INSERT INTO penjualan '
            '(nomor, tanggal, status, total, metode, nominal, kembalian, referensi) '
            'VALUES (?, ?, ?, ?, ?, ?, ?, ?)',
            (penjualan.nomor, penjualan.tanggal, 'LUNAS', penjualan.hitung_total(),
             pembayaran.metode, pembayaran.nominal, kembalian,
             getattr(pembayaran, 'referensi', None)))
        self._koneksi.executemany(
            'INSERT INTO item_penjualan '
            '(nomor_penjualan, kode_furniture, nama_furniture, harga_satuan, jumlah) '
            'VALUES (?, ?, ?, ?, ?)',
            [(penjualan.nomor, item.kode_furniture, item.nama_furniture,
              item.harga_satuan, item.jumlah) for item in penjualan.items])

    def semua(self):
        return [dict(row) for row in self._koneksi.execute(
            'SELECT * FROM penjualan ORDER BY tanggal DESC, rowid DESC').fetchall()]

    def cari(self, nomor):
        row = self._koneksi.execute('SELECT * FROM penjualan WHERE nomor = ?', (nomor,)).fetchone()
        if row is None:
            raise ValidasiError(f'Transaksi {nomor} tidak ditemukan.')
        result = dict(row)
        result['items'] = [dict(item) for item in self._koneksi.execute(
            'SELECT * FROM item_penjualan WHERE nomor_penjualan = ? ORDER BY id', (nomor,)).fetchall()]
        return result
