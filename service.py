"""Aturan bisnis dan batas transaksi; tidak menerima input atau mencetak output."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime

from exceptions import PenyimpananError, StokTidakCukupError, ValidasiError
from models import Furniture, Inventory, Penjualan, WITA, bilangan, teks
from repository import FurnitureRepository, InventoryRepository, PenjualanRepository


class POSService:
    def __init__(self, koneksi):
        self._koneksi = koneksi
        self.furniture_repo = FurnitureRepository(koneksi)
        self.inventory_repo = InventoryRepository(koneksi)
        self.penjualan_repo = PenjualanRepository(koneksi)

    @contextmanager
    def _akses(self, tulis=False):
        try:
            if tulis:
                # Reservasi penulisan sebelum membaca stok agar checkout bersamaan aman.
                with self._koneksi:
                    self._koneksi.execute('BEGIN IMMEDIATE')
                    yield
            else:
                yield
        except sqlite3.Error as error:
            raise PenyimpananError('Operasi database gagal. Perubahan dibatalkan; coba kembali.') from error

    @staticmethod
    def _kode(kode):
        return teks(kode, 'Kode', 30).upper()

    def tambah_furniture(self, kode, nama, kategori, harga):
        furniture = Furniture(kode, nama, kategori, harga)
        with self._akses(tulis=True):
            self.furniture_repo.tambah(furniture)
            self.inventory_repo.tambah(Inventory(furniture.kode))
        return furniture

    def daftar_furniture(self, termasuk_nonaktif=False):
        with self._akses():
            return self.furniture_repo.semua(termasuk_nonaktif)

    def cari_furniture(self, kode):
        with self._akses():
            return self.furniture_repo.cari(self._kode(kode))

    def ubah_furniture(self, kode, nama, kategori, harga):
        with self._akses(tulis=True):
            furniture = self.furniture_repo.cari(self._kode(kode))
            furniture.ubah_detail(nama, kategori, harga)
            self.furniture_repo.ubah(furniture)

    def hapus_furniture(self, kode):
        kode = self._kode(kode)
        with self._akses(tulis=True):
            self.furniture_repo.cari(kode)
            inventory = self.inventory_repo.cari(kode)
            if inventory.stok or self.furniture_repo.memiliki_riwayat(kode):
                raise ValidasiError('Produk memiliki stok atau riwayat. Gunakan nonaktifkan produk.')
            self.inventory_repo.hapus(kode)
            self.furniture_repo.hapus(kode)

    def _ubah_status(self, kode, aktif):
        with self._akses(tulis=True):
            furniture = self.furniture_repo.cari(self._kode(kode))
            if aktif:
                furniture.aktifkan()
            else:
                furniture.nonaktifkan()
            self.furniture_repo.ubah(furniture)

    def nonaktifkan_furniture(self, kode):
        self._ubah_status(kode, False)

    def aktifkan_furniture(self, kode):
        self._ubah_status(kode, True)

    def lihat_stok(self):
        with self._akses():
            return self.inventory_repo.semua()

    def stok_produk(self, kode):
        with self._akses():
            return self.inventory_repo.cari(self._kode(kode)).stok

    def _mutasi(self, kode, jumlah, jenis, keterangan, nomor=None):
        return dict(kode_furniture=kode, tanggal=datetime.now(WITA).isoformat(timespec='seconds'),
                    jenis=jenis, jumlah=jumlah, keterangan=keterangan, nomor_penjualan=nomor)

    def _sesuaikan_stok(self, kode, jumlah, jenis, keterangan):
        kode = self._kode(kode)
        jumlah = bilangan(jumlah, 'Jumlah')
        keterangan = teks(keterangan, 'Keterangan')
        with self._akses(tulis=True):
            inventory = self.inventory_repo.cari(kode)
            if jenis == 'MASUK':
                inventory.tambah_stok(jumlah)
            else:
                inventory.kurangi_stok(jumlah, keterangan)
            self.inventory_repo.ubah(inventory)
            self.inventory_repo.catat_mutasi(self._mutasi(kode, jumlah, jenis, keterangan))

    def tambah_stok(self, kode, jumlah, keterangan):
        self._sesuaikan_stok(kode, jumlah, 'MASUK', keterangan)

    def catat_barang_rusak(self, kode, jumlah, keterangan):
        self._sesuaikan_stok(kode, jumlah, 'RUSAK', keterangan)

    def riwayat_stok(self, kode=None):
        with self._akses():
            if kode:
                kode = self._kode(kode)
                self.furniture_repo.cari(kode)
            return self.inventory_repo.riwayat_mutasi(kode)

    def buat_penjualan(self):
        return Penjualan()

    def _pastikan_bisa_dijual(self, kode, jumlah):
        furniture = self.furniture_repo.cari(kode)
        if not furniture.aktif:
            raise ValidasiError(f'Produk {kode} nonaktif.')
        stok = self.inventory_repo.cari(kode).stok
        if jumlah > stok:
            raise StokTidakCukupError(f'Stok {kode} hanya {stok}; diminta {jumlah}.')
        return furniture

    def tambah_item(self, penjualan, kode, jumlah):
        penjualan.pastikan_draft()
        kode = self._kode(kode)
        jumlah = bilangan(jumlah, 'Jumlah')
        existing = sum(i.jumlah for i in penjualan.items if i.kode_furniture == kode)
        with self._akses():
            furniture = self._pastikan_bisa_dijual(kode, existing + jumlah)
        penjualan.tambah_item(furniture, jumlah)

    def ubah_item(self, penjualan, kode, jumlah):
        penjualan.pastikan_draft()
        kode = self._kode(kode)
        jumlah = bilangan(jumlah, 'Jumlah')
        with self._akses():
            self._pastikan_bisa_dijual(kode, jumlah)
        penjualan.ubah_jumlah(kode, jumlah)

    def hapus_item(self, penjualan, kode):
        penjualan.hapus_item(self._kode(kode))

    def checkout(self, penjualan, pembayaran):
        penjualan.pastikan_draft()
        if not penjualan.items:
            raise ValidasiError('Keranjang masih kosong.')
        kembalian = pembayaran.proses(penjualan.hitung_total())
        with self._akses(tulis=True):
            for item in penjualan.items:
                self._pastikan_bisa_dijual(item.kode_furniture, item.jumlah)
            self.penjualan_repo.simpan(penjualan, pembayaran, kembalian)
            for item in penjualan.items:
                inventory = self.inventory_repo.cari(item.kode_furniture)
                inventory.kurangi_stok(item.jumlah, 'PENJUALAN')
                self.inventory_repo.ubah(inventory)
                self.inventory_repo.catat_mutasi(self._mutasi(
                    item.kode_furniture, item.jumlah, 'PENJUALAN',
                    'Penjualan ' + penjualan.nomor, penjualan.nomor))
        # Objek baru dianggap lunas setelah commit database berhasil.
        penjualan.selesaikan(pembayaran)
        return kembalian

    def riwayat_penjualan(self):
        with self._akses():
            return self.penjualan_repo.semua()

    def detail_penjualan(self, nomor):
        with self._akses():
            return self.penjualan_repo.cari(teks(nomor, 'Nomor penjualan', 50).upper())
