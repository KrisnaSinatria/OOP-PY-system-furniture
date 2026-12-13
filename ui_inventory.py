"""TUI persediaan dan riwayat perubahan stok."""

from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from exceptions import FurnitureError
from ui_produk import input_angka, input_teks, tampilkan_error


def tampilkan_stok(service, console):
    rows = service.lihat_stok()
    if not rows:
        console.print('Belum ada produk. Tambahkan produk terlebih dahulu.', style='yellow')
        return
    table = Table(title='Inventory Furniture')
    for name in ['Kode', 'Nama', 'Stok', 'Status']:
        table.add_column(name)
    for row in rows:
        table.add_row(Text(row['kode']), Text(row['nama']), str(row['stok']),
                      'Aktif' if row['aktif'] else 'Nonaktif')
    console.print(table)


def tampilkan_mutasi(service, console, kode=None):
    rows = service.riwayat_stok(kode)
    if not rows:
        console.print('Belum ada perubahan stok.', style='yellow')
        return
    table = Table(title='Riwayat Stok')
    for name in ['Waktu', 'Kode', 'Jenis', 'Jumlah', 'Keterangan']:
        table.add_column(name)
    for row in rows:
        arah = '+' if row['jenis'] == 'MASUK' else '-'
        table.add_row(row['tanggal'], Text(row['kode_furniture']), row['jenis'],
                      arah + str(row['jumlah']), Text(row['keterangan']))
    console.print(table)


def menu_inventory(service, console):
    while True:
        console.print(Panel('1. Lihat stok\n2. Tambah stok masuk\n3. Catat barang rusak\n'
                            '4. Riwayat seluruh stok\n5. Riwayat per produk\n0. Kembali',
                            title='Inventory', border_style='cyan'))
        pilihan = Prompt.ask('Pilih', choices=['1', '2', '3', '4', '5', '0'], console=console)
        if pilihan == '0':
            return
        try:
            if pilihan == '1':
                tampilkan_stok(service, console)
            elif pilihan == '4':
                tampilkan_mutasi(service, console)
            elif pilihan == '5':
                tampilkan_mutasi(service, console, input_teks(console, 'Kode produk'))
            else:
                console.print('Ketik /b pada formulir untuk batal.', style='dim')
                kode = input_teks(console, 'Kode produk')
                service.cari_furniture(kode)
                console.print(f'Stok saat ini: {service.stok_produk(kode)}')
                jumlah = input_angka(console, 'Jumlah unit')
                keterangan = input_teks(console, 'Keterangan')
                if Confirm.ask('Simpan perubahan stok?', default=False, console=console):
                    if pilihan == '2':
                        service.tambah_stok(kode, jumlah, keterangan)
                    else:
                        service.catat_barang_rusak(kode, jumlah, keterangan)
                    console.print('Stok diperbarui dan perubahan dicatat.', style='green')
        except FurnitureError as error:
            tampilkan_error(console, error)
