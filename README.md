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

Diagram berikut merupakan rancangan tujuh class utama POS furniture, belum implementasi kode.
Aplikasi digunakan oleh satu operator tanpa login atau autentikasi.

```mermaid
classDiagram
    direction TB

    class Furniture {
        -str kode
        -str nama
        -str kategori
        -int harga
        +ubah_detail(nama, kategori, harga)
    }

    class Inventory {
        -int stok
        +tambah_stok(jumlah)
        +kurangi_stok(jumlah, alasan)
    }

    class Penjualan {
        -str nomor
        -datetime tanggal
        -str status
        +tambah_item(furniture, jumlah)
        +ubah_jumlah(kode, jumlah)
        +hapus_item(kode)
        +hitung_total() int
        +selesaikan(pembayaran)
    }

    class ItemPenjualan {
        -str kode_furniture
        -str nama_furniture
        -int harga_satuan
        -int jumlah
        +ubah_jumlah(jumlah)
        +subtotal() int
    }

    class Pembayaran {
        <<abstract>>
        #int nominal
        +proses(total)* int
    }

    class PembayaranTunai {
        +proses(total) int
    }

    class PembayaranTransfer {
        -str referensi
        +proses(total) int
    }

    Furniture "1" -- "1" Inventory : memiliki
    Penjualan "1" *-- "0..*" ItemPenjualan : berisi
    ItemPenjualan "0..*" --> "1" Furniture : mengacu pada
    Penjualan "1" -- "0..1" Pembayaran : menggunakan

    Pembayaran <|-- PembayaranTunai
    Pembayaran <|-- PembayaranTransfer
```

- `Furniture`: identitas dan harga produk.
- `Inventory`: stok produk, penambahan stok, dan pengurangan karena penjualan atau kerusakan.
- `Penjualan`: keranjang, total belanja, dan penyelesaian transaksi.
- `ItemPenjualan`: jumlah barang serta salinan nama dan harga pada transaksi.
- `Pembayaran`: abstract base class untuk kontrak pemrosesan pembayaran.
- `PembayaranTunai`: memvalidasi nominal dan menghitung kembalian.
- `PembayaranTransfer`: memvalidasi nominal dan referensi; dana masuk dikonfirmasi manual oleh kasir.

Penjualan draft boleh kosong. Saat selesai, penjualan wajib memiliki minimal satu
item dan satu pembayaran. Stok dikurangi saat checkout berhasil.

Tanda `-` menunjukkan private, `#` protected, dan `+` publik. Tanda `*` pada
`proses()` menunjukkan abstract method. Implementasi Python akan menggunakan
property untuk akses atribut, ABC/abstractmethod untuk abstraksi, serta overriding
pada kedua turunan pembayaran.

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
