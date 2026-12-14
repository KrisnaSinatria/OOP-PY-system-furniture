"""Jalankan: python main.py. Gunakan --db untuk memilih database lain."""

import argparse
import sqlite3

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from database import DB_PATH, buka_koneksi, siapkan_skema
from exceptions import FurnitureError
from service import POSService
from ui_inventory import menu_inventory
from ui_penjualan import menu_penjualan, menu_riwayat
from ui_produk import menu_produk, tampilkan_error


def main(argv=None):
    parser = argparse.ArgumentParser(description='POS Furniture - satu operator tanpa login')
    parser.add_argument('--db', default=str(DB_PATH), help='Lokasi file SQLite (opsional)')
    args = parser.parse_args(argv)
    console = Console()
    koneksi = None
    try:
        koneksi = buka_koneksi(args.db)
        siapkan_skema(koneksi)
        service = POSService(koneksi)
        console.print('POS Furniture | Ketik /b pada formulir untuk membatalkan.', style='dim')
        menus = {'1': menu_produk, '2': menu_inventory,
                 '3': menu_penjualan, '4': menu_riwayat}
        while True:
            console.print(Panel('1. Kelola produk\n2. Inventory\n3. Transaksi penjualan\n'
                                '4. Riwayat penjualan\n0. Keluar',
                                title='POS Furniture', border_style='cyan'))
            pilihan = Prompt.ask('Pilih menu', choices=['1', '2', '3', '4', '0'], console=console)
            if pilihan == '0':
                break
            try:
                menus[pilihan](service, console)
            except FurnitureError as error:
                tampilkan_error(console, error)
    except (KeyboardInterrupt, EOFError):
        console.print('\nInput diakhiri. Keranjang yang belum dibayar tidak disimpan.', style='yellow')
    except (sqlite3.Error, OSError) as error:
        console.print('Gagal membuka/menyiapkan database:', str(error), style='red', markup=False)
        return 1
    finally:
        if koneksi is not None:
            koneksi.close()
    console.print('Sampai jumpa!')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
