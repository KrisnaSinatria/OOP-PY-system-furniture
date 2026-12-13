"""Persiapan koneksi SQLite. Skema tabel ditambahkan saat fitur dibuat."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "furniture.db"


def buka_koneksi(path=DB_PATH):
    """Buka database dan aktifkan pemeriksaan foreign key."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    koneksi = sqlite3.connect(path)
    koneksi.row_factory = sqlite3.Row
    koneksi.execute("PRAGMA foreign_keys = ON")
    return koneksi
