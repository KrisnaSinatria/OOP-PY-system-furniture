"""TUI keranjang, pembayaran, struk, dan riwayat transaksi."""

from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table
from rich.text import Text

from exceptions import FurnitureError, PenyimpananError, ValidasiError
from models import PembayaranTransfer, PembayaranTunai
from ui_produk import (input_angka, input_teks, rupiah, tampilkan_error,
                       tampilkan_produk)


def tampilkan_keranjang(penjualan, console):
    table = Table(title='Keranjang Penjualan')
    for name in ['Kode', 'Nama', 'Harga', 'Jumlah', 'Subtotal']:
        table.add_column(name)
    for item in penjualan.items:
        table.add_row(Text(item.kode_furniture), Text(item.nama_furniture),
                      rupiah(item.harga_satuan), str(item.jumlah), rupiah(item.subtotal()))
    console.print(table)
    console.print('Total:', rupiah(penjualan.hitung_total()), style='bold cyan')


def tampilkan_struk(detail, console):
    console.print(Panel('Pembayaran lunas', title='Struk Penjualan', border_style='green'))
    console.print('Nomor:', detail['nomor'], markup=False)
    console.print('Waktu:', detail['tanggal'], markup=False)
    table = Table()
    for name in ['Kode', 'Barang', 'Harga', 'Jumlah', 'Subtotal']:
        table.add_column(name)
    for item in detail['items']:
        table.add_row(Text(item['kode_furniture']), Text(item['nama_furniture']),
                      rupiah(item['harga_satuan']), str(item['jumlah']),
                      rupiah(item['harga_satuan'] * item['jumlah']))
    console.print(table)
    console.print('Total:', rupiah(detail['total']))
    console.print('Metode:', detail['metode'])
    console.print('Diterima:', rupiah(detail['nominal']))
    console.print('Kembalian:', rupiah(detail['kembalian']))
    if detail.get('referensi'):
        console.print('Referensi:', detail['referensi'], markup=False)


def _bayar(service, penjualan, console):
    if not penjualan.items:
        raise ValidasiError('Keranjang masih kosong.')
    tampilkan_keranjang(penjualan, console)
    metode = Prompt.ask('Pembayaran: 1 Tunai / 2 Transfer / 0 Kembali',
                        choices=['1', '2', '0'], console=console)
    if metode == '0':
        return False
    nominal = input_angka(console, 'Nominal diterima dalam rupiah')
    if metode == '1':
        pembayaran = PembayaranTunai(nominal)
    else:
        referensi = input_teks(console, 'Referensi transfer')
        pembayaran = PembayaranTransfer(nominal, referensi)
    kembalian = pembayaran.proses(penjualan.hitung_total())
    if metode == '2':
        console.print('Periksa dana masuk pada rekening toko. Aplikasi tidak terhubung ke bank.', style='yellow')
        if not Confirm.ask('Dana sudah masuk ke rekening toko?', default=False, console=console):
            console.print('Transfer belum dikonfirmasi. Keranjang tetap tersedia; stok belum berubah.', style='yellow')
            return False
    console.print('Kembalian:', rupiah(kembalian))
    if not Confirm.ask('Selesaikan transaksi dan simpan?', default=False, console=console):
        return False
    service.checkout(penjualan, pembayaran)
    # Struk menggunakan snapshot transaksi yang baru saja berhasil, tanpa query tambahan.
    detail = dict(nomor=penjualan.nomor, tanggal=penjualan.tanggal,
                  total=penjualan.hitung_total(), metode=pembayaran.metode,
                  nominal=pembayaran.nominal, kembalian=kembalian,
                  referensi=getattr(pembayaran, 'referensi', None),
                  items=[dict(kode_furniture=i.kode_furniture, nama_furniture=i.nama_furniture,
                              harga_satuan=i.harga_satuan, jumlah=i.jumlah) for i in penjualan.items])
    console.print('Transaksi berhasil disimpan. Stok telah dikurangi.', style='green')
    tampilkan_struk(detail, console)
    return True


def menu_penjualan(service, console):
    penjualan = service.buat_penjualan()
    while True:
        tampilkan_keranjang(penjualan, console)
        console.print(Panel('1. Lihat produk\n2. Tambah barang\n3. Ubah jumlah\n'
                            '4. Hapus item\n5. Bayar\n0. Batalkan / kembali',
                            title='Transaksi Penjualan', border_style='cyan'))
        pilihan = Prompt.ask('Pilih', choices=['1', '2', '3', '4', '5', '0'], console=console)
        try:
            if pilihan == '0':
                if not penjualan.items or Confirm.ask('Batalkan keranjang ini?', default=False, console=console):
                    console.print('Keranjang ditutup. Stok tidak berubah.', style='yellow')
                    return
            elif pilihan == '1':
                tampilkan_produk(service, console)
            elif pilihan in ('2', '3'):
                kode = input_teks(console, 'Kode produk')
                jumlah = input_angka(console, 'Jumlah unit')
                if pilihan == '2':
                    service.tambah_item(penjualan, kode, jumlah)
                else:
                    service.ubah_item(penjualan, kode, jumlah)
            elif pilihan == '4':
                service.hapus_item(penjualan, input_teks(console, 'Kode produk'))
            elif pilihan == '5' and _bayar(service, penjualan, console):
                return
        except FurnitureError as error:
            tampilkan_error(console, error)


def menu_riwayat(service, console):
    while True:
        try:
            rows = service.riwayat_penjualan()
            if not rows:
                console.print('Belum ada penjualan.', style='yellow')
                return
            table = Table(title='Riwayat Penjualan')
            for name in ['Nomor', 'Waktu', 'Metode', 'Total']:
                table.add_column(name)
            for row in rows:
                table.add_row(row['nomor'], row['tanggal'], row['metode'], rupiah(row['total']))
            console.print(table)
            pilihan = Prompt.ask('1 Detail transaksi / 0 Kembali', choices=['1', '0'], console=console)
            if pilihan == '0':
                return
            nomor = input_teks(console, 'Nomor penjualan')
            tampilkan_struk(service.detail_penjualan(nomor), console)
        except FurnitureError as error:
            tampilkan_error(console, error)
            if isinstance(error, PenyimpananError):
                return
