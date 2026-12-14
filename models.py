"""Tujuh class domain POS. Tidak mengakses database atau mencetak ke layar."""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from exceptions import (PembayaranTidakValidError, StokTidakCukupError,
                        ValidasiError)

BATAS_ANGKA = 9_000_000_000_000_000_000
WITA = timezone(timedelta(hours=8), name='WITA')


def teks(nilai, label, maksimum=200):
    if not isinstance(nilai, str) or not nilai.strip():
        raise ValidasiError(f'{label} wajib diisi.')
    nilai = nilai.strip()
    if len(nilai) > maksimum or any(ord(c) < 32 or ord(c) == 127 for c in nilai):
        raise ValidasiError(f'{label} maksimal {maksimum} karakter tanpa karakter kontrol.')
    return nilai


def bilangan(nilai, label, minimum=1):
    if type(nilai) is not int or not minimum <= nilai <= BATAS_ANGKA:
        raise ValidasiError(f'{label} harus bilangan bulat antara {minimum} dan {BATAS_ANGKA}.')
    return nilai


class Furniture:
    def __init__(self, kode, nama, kategori, harga, aktif=True):
        self.__kode = teks(kode, 'Kode', 30).upper()
        self.nama = nama
        self.kategori = kategori
        self.harga = harga
        self.__aktif = bool(aktif)

    @property
    def kode(self):
        return self.__kode

    @property
    def nama(self):
        return self.__nama

    @nama.setter
    def nama(self, nilai):
        self.__nama = teks(nilai, 'Nama')

    @property
    def kategori(self):
        return self.__kategori

    @kategori.setter
    def kategori(self, nilai):
        self.__kategori = teks(nilai, 'Kategori', 100)

    @property
    def harga(self):
        return self.__harga

    @harga.setter
    def harga(self, nilai):
        self.__harga = bilangan(nilai, 'Harga')

    @property
    def aktif(self):
        return self.__aktif

    def ubah_detail(self, nama, kategori, harga):
        # Validasi seluruh nilai sebelum mengubah objek.
        nama = teks(nama, 'Nama')
        kategori = teks(kategori, 'Kategori', 100)
        harga = bilangan(harga, 'Harga')
        self.nama, self.kategori, self.harga = nama, kategori, harga

    def nonaktifkan(self):
        self.__aktif = False

    def aktifkan(self):
        self.__aktif = True


class Inventory:
    def __init__(self, kode_furniture, stok=0):
        self.__kode_furniture = teks(kode_furniture, 'Kode', 30).upper()
        self.__stok = bilangan(stok, 'Stok', minimum=0)

    @property
    def kode_furniture(self):
        return self.__kode_furniture

    @property
    def stok(self):
        return self.__stok

    def tambah_stok(self, jumlah):
        jumlah = bilangan(jumlah, 'Jumlah')
        self.__stok = bilangan(self.stok + jumlah, 'Stok', minimum=0)

    def kurangi_stok(self, jumlah, alasan):
        jumlah = bilangan(jumlah, 'Jumlah')
        teks(alasan, 'Alasan')
        if jumlah > self.stok:
            raise StokTidakCukupError(
                f'Stok {self.kode_furniture} hanya {self.stok}; diminta {jumlah}.')
        self.__stok -= jumlah


class ItemPenjualan:
    def __init__(self, kode_furniture, nama_furniture, harga_satuan, jumlah):
        self.__kode_furniture = teks(kode_furniture, 'Kode', 30).upper()
        self.__nama_furniture = teks(nama_furniture, 'Nama')
        self.__harga_satuan = bilangan(harga_satuan, 'Harga')
        self.ubah_jumlah(jumlah)

    @property
    def kode_furniture(self):
        return self.__kode_furniture

    @property
    def nama_furniture(self):
        return self.__nama_furniture

    @property
    def harga_satuan(self):
        return self.__harga_satuan

    @property
    def jumlah(self):
        return self.__jumlah

    def ubah_jumlah(self, jumlah):
        jumlah = bilangan(jumlah, 'Jumlah')
        bilangan(jumlah * self.harga_satuan, 'Subtotal')
        self.__jumlah = jumlah

    def subtotal(self):
        return self.harga_satuan * self.jumlah


class Penjualan:
    def __init__(self):
        sekarang = datetime.now(WITA)
        self.__tanggal = sekarang.isoformat(timespec='seconds')
        self.__nomor = f'PJL-{sekarang:%Y%m%d}-{uuid4().hex[:12].upper()}'
        self.__items = []
        self.__status = 'DRAFT'

    @property
    def nomor(self):
        return self.__nomor

    @property
    def tanggal(self):
        return self.__tanggal

    @property
    def status(self):
        return self.__status

    @property
    def items(self):
        # Kembalikan salinan, agar pemanggil tidak mengubah isi keranjang langsung.
        return tuple(ItemPenjualan(i.kode_furniture, i.nama_furniture,
                                   i.harga_satuan, i.jumlah) for i in self.__items)

    def pastikan_draft(self):
        if self.status != 'DRAFT':
            raise ValidasiError('Transaksi sudah lunas dan tidak dapat diubah.')

    def _cari_item(self, kode):
        kode = teks(kode, 'Kode', 30).upper()
        for item in self.__items:
            if item.kode_furniture == kode:
                return item
        raise ValidasiError(f'{kode} tidak ada di keranjang.')

    def tambah_item(self, furniture, jumlah):
        self.pastikan_draft()
        jumlah = bilangan(jumlah, 'Jumlah')
        if not furniture.aktif:
            raise ValidasiError('Produk nonaktif tidak dapat dijual.')
        for item in self.__items:
            if item.kode_furniture == furniture.kode:
                self.ubah_jumlah(furniture.kode, item.jumlah + jumlah)
                return
        item = ItemPenjualan(furniture.kode, furniture.nama, furniture.harga, jumlah)
        bilangan(self.hitung_total() + item.subtotal(), 'Total')
        self.__items.append(item)

    def ubah_jumlah(self, kode, jumlah):
        self.pastikan_draft()
        item = self._cari_item(kode)
        jumlah = bilangan(jumlah, 'Jumlah')
        bilangan(self.hitung_total() - item.subtotal() + item.harga_satuan * jumlah, 'Total')
        item.ubah_jumlah(jumlah)

    def hapus_item(self, kode):
        self.pastikan_draft()
        self.__items.remove(self._cari_item(kode))

    def hitung_total(self):
        return sum(item.subtotal() for item in self.__items)

    def selesaikan(self, pembayaran):
        self.pastikan_draft()
        if not self.__items:
            raise ValidasiError('Keranjang masih kosong.')
        kembalian = pembayaran.proses(self.hitung_total())
        self.__status = 'LUNAS'
        return kembalian


class Pembayaran(ABC):
    def __init__(self, nominal):
        self._nominal = bilangan(nominal, 'Nominal pembayaran')

    @property
    def nominal(self):
        return self._nominal

    @property
    @abstractmethod
    def metode(self):
        """Nama metode untuk penyimpanan transaksi."""

    @abstractmethod
    def proses(self, total):
        """Validasi pembayaran dan kembalikan jumlah kembalian."""


class PembayaranTunai(Pembayaran):
    @property
    def metode(self):
        return 'TUNAI'

    def proses(self, total):
        bilangan(total, 'Total')
        if self.nominal < total:
            raise PembayaranTidakValidError('Nominal tunai kurang dari total belanja.')
        return self.nominal - total


class PembayaranTransfer(Pembayaran):
    def __init__(self, nominal, referensi):
        super().__init__(nominal)
        try:
            self.__referensi = teks(referensi, 'Referensi transfer', 100)
        except ValidasiError as error:
            raise PembayaranTidakValidError(str(error)) from error

    @property
    def metode(self):
        return 'TRANSFER'

    @property
    def referensi(self):
        return self.__referensi

    def proses(self, total):
        bilangan(total, 'Total')
        if self.nominal != total:
            raise PembayaranTidakValidError('Nominal transfer harus sama dengan total belanja.')
        return 0
