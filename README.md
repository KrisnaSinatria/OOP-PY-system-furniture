# Sistem Furniture — Proyek UAS PBO

Boilerplate aplikasi TUI Python untuk proyek kelompok beranggotakan tiga orang.
Studi kasus sementara: pengelolaan furniture. Ruang lingkup fitur akan disepakati kelompok.

## Status awal

- Menu terminal dengan Rich, perulangan, dan opsi keluar.
- Koneksi SQLite; file database otomatis dibuat di `data/furniture.db`.
- Kerangka custom exception `FurnitureError`.
- Belum ada skema tabel, CRUD, atau implementasi lengkap pilar OOP.

## Instalasi dan menjalankan

Gunakan Python 3.10 atau lebih baru. Contoh berikut memakai Git Bash di Windows.
Ganti URL contoh dengan URL repository kelompok yang sebenarnya.

```bash
git clone <URL_REPOSITORY_KELOMPOK>
cd UAS-PBO-PY-system-furniture
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python main.py
```

Pada macOS/Linux, aktivasi menggunakan `source .venv/bin/activate`.
Setelah selesai, jalankan `deactivate` untuk keluar dari virtual environment.
Setiap anggota memasang dependency pada komputernya sendiri; `.venv` tidak masuk Git.

## Struktur awal

```text
.
├── README.md
├── requirements.txt
├── .gitignore
├── main.py
├── database.py
├── exceptions.py
└── data/
    └── .gitkeep
```

`models.py`, `repository.py`, dan `service.py` akan ditambahkan saat pengembangan
untuk memisahkan objek domain, query SQL, dan aturan bisnis.

## Rancangan class dan hubungan

Belum ditetapkan. Lengkapi tabel ini setelah rancangan disepakati.

| Class | Tanggung jawab | Hubungan dengan class lain |
| --- | --- | --- |
| FurnitureError | Exception dasar aplikasi | Turunan Exception |

Aplikasi akhir harus memiliki minimal empat class serta encapsulation dengan
property, inheritance, overriding, dan abstraksi menggunakan ABC/abstractmethod.

## Struktur database

Belum ada tabel. Tambahkan dokumentasi kolom, tipe data, primary key, foreign key,
dan relasi setelah skema dirancang. Semua input SQL harus memakai parameterized query.

## Fitur dan tangkapan layar

Menu awal tersedia. CRUD dan fitur studi kasus belum diimplementasikan.
Tambahkan tangkapan layar fitur setelah pengembangan.


## Alur kontribusi GitHub

Branch `main` menjadi dasar integrasi. Setiap anggota membuat branch sendiri,
melakukan commit pekerjaannya sendiri, lalu membuka pull request ke `main`.
Contoh setelah commit awal tersedia:

```bash
git switch main
git switch -c krisna-dev
```

Branch anggota lain dibuat menggunakan nama masing-masing. Commit awal dan
branch anggota belum dibuat pada boilerplate ini. Jangan commit password,
virtual environment, atau database lokal.

## Target pengumpulan

Link repository dikumpulkan satu anggota melalui Online text LMS paling lambat
25 Desember 2026 pukul 23.59 WITA. Ujian: 28 Desember 2026.
