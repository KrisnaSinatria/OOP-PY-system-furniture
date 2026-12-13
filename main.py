"""Entry point boilerplate sistem furniture."""

import sqlite3

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt

from database import buka_koneksi

console = Console()


def main():
    try:
        koneksi = buka_koneksi()
    except (sqlite3.Error, OSError) as error:
        console.print("Gagal membuka database:", str(error), style="red", markup=False)
        return 1

    try:
        while True:
            console.print(Panel(
                "1. Tentang aplikasi\n0. Keluar",
                title="Sistem Furniture",
                border_style="cyan",
            ))
            pilihan = Prompt.ask("Pilih menu", choices=["1", "0"])
            if pilihan == "0":
                break
            console.print(
                "Boilerplate proyek UAS PBO. Fitur pengelolaan furniture "
                "akan dikembangkan oleh anggota kelompok."
            )
    except (KeyboardInterrupt, EOFError):
        console.print("\nInput diakhiri.")
    finally:
        koneksi.close()

    console.print("Sampai jumpa!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
