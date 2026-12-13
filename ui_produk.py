"""TUI produk dan helper tampilan/input yang digunakan menu lain."""

from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from exceptions import FurnitureError, InputDibatalkanError, ValidasiError
from models import bilangan, teks


def rupiah(nilai):
    return 'Rp' + f'{nilai:,}'.replace(',', '.')


def tampilkan_error(console, error):
    console.print(str(error), style='bold red', markup=False)


def input_teks(console, label, default=None):
    while True:
        # Rich mengembalikan nilai default saat Enter; jangan gunakan None.
        nilai = Prompt.ask(label, default='' if default is None else default, console=console)
        if nilai.strip().lower() == '/b':
            raise InputDibatalkanError('Input dibatalkan.')
        try:
            return teks(nilai, label)
        except ValidasiError as error:
            tampilkan_error(console, error)


def input_angka(console, label, default=None):
    while True:
        nilai = input_teks(console, label, None if default is None else str(default))
        try:
            return bilangan(int(nilai), label)
        except (ValueError, ValidasiError):
            console.print('Masukkan bilangan bulat positif tanpa titik/koma. /b untuk batal.', style='yellow')


def tampilkan_produk(service, console, termasuk_nonaktif=False):
    products = service.daftar_furniture(termasuk_nonaktif)
    if not products:
        console.print('Belum ada produk yang dapat ditampilkan.', style='yellow')
        return
    stocks = {row['kode']: row['stok'] for row in service.lihat_stok()}
    table = Table(title='Daftar Furniture')
    for name in ['Kode', 'Nama', 'Kategori', 'Harga', 'Stok', 'Status']:
        table.add_column(name, justify='right' if name in ('Harga', 'Stok') else 'left')
    for item in products:
        # Seluruh data pengguna diperlakukan sebagai teks, bukan markup Rich.
        table.add_row(Text(item.kode), Text(item.nama), Text(item.kategori),
                      rupiah(item.harga), str(stocks[item.kode]),
                      'Aktif' if item.aktif else 'Nonaktif')
    console.print(table)


def menu_produk(service, console):
    while True:
        console.print(Panel(
            '1. Lihat semua produk\n2. Tambah produk\n3. Ubah produk\n'
            '4. Hapus permanen\n5. Nonaktifkan produk\n6. Aktifkan produk\n0. Kembali',
            title='Kelola Produk', border_style='cyan'))
        pilihan = Prompt.ask('Pilih', choices=['1', '2', '3', '4', '5', '6', '0'], console=console)
        if pilihan == '0':
            return
        try:
            if pilihan == '1':
                tampilkan_produk(service, console, termasuk_nonaktif=True)
                continue
            console.print('Ketik /b pada formulir untuk batal.', style='dim')
            kode = input_teks(console, 'Kode produk')
            if pilihan == '2':
                nama = input_teks(console, 'Nama produk')
                kategori = input_teks(console, 'Kategori')
                harga = input_angka(console, 'Harga rupiah')
                service.tambah_furniture(kode, nama, kategori, harga)
                console.print('Produk ditambahkan dengan stok 0. Tambah stok melalui menu Inventory.', style='green')
            elif pilihan == '3':
                item = service.cari_furniture(kode)
                nama = input_teks(console, 'Nama produk', item.nama)
                kategori = input_teks(console, 'Kategori', item.kategori)
                harga = input_angka(console, 'Harga rupiah', item.harga)
                service.ubah_furniture(kode, nama, kategori, harga)
                console.print('Produk diperbarui.', style='green')
            elif pilihan == '4':
                item = service.cari_furniture(kode)
                console.print('Produk akan dihapus:', item.kode, item.nama, markup=False)
                if Confirm.ask('Hapus permanen? Hanya produk tanpa stok dan riwayat', default=False, console=console):
                    service.hapus_furniture(kode)
                    console.print('Produk dihapus.', style='green')
            elif pilihan == '5':
                if Confirm.ask('Nonaktifkan produk ini?', default=False, console=console):
                    service.nonaktifkan_furniture(kode)
                    console.print('Produk dinonaktifkan. Riwayat tetap tersimpan.', style='green')
            elif pilihan == '6':
                service.aktifkan_furniture(kode)
                console.print('Produk diaktifkan.', style='green')
        except FurnitureError as error:
            tampilkan_error(console, error)
