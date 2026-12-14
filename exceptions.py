"""Kesalahan domain yang dapat ditangani antarmuka terminal."""


class FurnitureError(Exception):
    """Induk seluruh kesalahan aplikasi."""


class ValidasiError(FurnitureError):
    """Data atau tindakan tidak memenuhi aturan aplikasi."""


class BarangTidakDitemukanError(FurnitureError):
    """Kode produk tidak ditemukan."""


class KodeDuplikatError(FurnitureError):
    """Kode produk sudah digunakan."""


class StokTidakCukupError(FurnitureError):
    """Stok tidak mencukupi untuk pengurangan."""


class PembayaranTidakValidError(FurnitureError):
    """Pembayaran tidak memenuhi total transaksi."""


class PenyimpananError(FurnitureError):
    """Operasi database gagal."""


class InputDibatalkanError(FurnitureError):
    """Operator membatalkan formulir melalui /b."""
