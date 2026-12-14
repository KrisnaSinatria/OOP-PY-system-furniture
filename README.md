# POS Furniture — Proyek UAS PBO

Aplikasi kasir furniture berbasis terminal dengan Python, Rich, dan SQLite.
Digunakan satu operator tanpa login atau autentikasi. Pembayaran langsung lunas;
belum mencakup DP, cicilan, pengiriman, retur, atau integrasi bank.

## Instalasi dan menjalankan

Python 3.10 atau lebih baru. Contoh berikut menggunakan **Git Bash pada Windows**.
Setelah clone repository kelompok, masuk ke folder proyek lalu jalankan:

```bash
cd /c/Users/ketut/OneDrive/Desktop/UAS-PBO-PY-system-furniture
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python main.py
```

Jika `.venv` sudah tersedia, cukup aktivasi lalu jalankan `python main.py`.
Di macOS/Linux, gunakan `source .venv/bin/activate`.
Setiap anggota memasang dependency sendiri; `.venv` tidak ikut Git.
SQLite sudah termasuk Python sehingga tidak perlu diinstal melalui pip.

Database dan tabel dibuat otomatis saat aplikasi pertama dijalankan.
Database awal kosong: daftarkan produk, lalu tambahkan stok lewat menu Inventory.
Untuk mencoba aplikasi pada database lain:

```bash
python main.py --db data/percobaan.db
```

DB Browser for SQLite dapat membuka `data/furniture.db` untuk memeriksa data.
Tutup transaksi edit di DB Browser sebelum menjalankan penulisan dari aplikasi.
Waktu transaksi disimpan dengan zona WITA (`+08:00`).

## Menu dan fitur

| Menu | Fitur |
| --- | --- |
| Kelola produk | Tambah, lihat, ubah, hapus permanen, nonaktifkan, dan aktifkan produk |
| Inventory | Lihat stok, stok masuk, barang rusak, riwayat seluruh stok/per produk |
| Transaksi penjualan | Lihat produk, tambah item, ubah jumlah, hapus item, tunai/transfer, struk |
| Riwayat penjualan | Daftar transaksi lunas dan detail struk |

Ketik `/b` pada input formulir untuk membatalkan. Menu menyediakan opsi `0`
untuk kembali/keluar. Keranjang belum dibayar hanya berada di memori dan tidak
disimpan ketika dibatalkan atau aplikasi ditutup. Ctrl+C mengakhiri aplikasi.
Harga dan nominal dimasukkan sebagai bilangan bulat rupiah tanpa titik/koma.

### Aturan bisnis

- Kode produk unik, diubah menjadi huruf kapital, dan tidak dapat diganti.
- Produk baru memiliki stok nol. Tambahkan stok melalui menu Inventory.
- Jumlah harus positif; stok tidak boleh negatif. Setiap perubahan stok dicatat.
- Produk dapat dihapus permanen hanya jika stok nol dan belum memiliki riwayat.
  Produk dengan stok atau riwayat dapat dinonaktifkan, lalu diaktifkan kembali.
- Keranjang tidak mengurangi atau mereservasi stok. Stok diperiksa kembali saat checkout.
- Nama dan harga item disalin saat ditambahkan ke keranjang. Perubahan produk
  tidak mengubah item yang sudah ada ataupun transaksi lama.
- Tunai: nominal minimal sebesar total; aplikasi menghitung kembalian.
- Transfer: nominal harus pas dan referensi wajib diisi. Kasir memeriksa dana
  masuk di rekening toko, kemudian mengonfirmasi melalui terminal.
  Aplikasi tidak memverifikasi transfer melalui API bank.
- Checkout menyimpan penjualan dan item, memperbarui stok, serta mencatat mutasi
  dalam satu transaksi SQLite. Jika gagal, semuanya di-rollback.
- Riwayat penjualan lunas dan mutasi stok tidak diedit/dihapus melalui menu.

## Struktur proyek dan pemisahan layer

```text
.
├── main.py                 # Entry point dan menu utama
├── models.py               # Tujuh class domain dan validasi objek
├── database.py             # Koneksi dan skema SQLite
├── repository.py           # Query SQL berparameter
├── service.py              # Aturan bisnis dan transaksi database
├── exceptions.py           # Custom exception
├── ui_produk.py            # TUI produk dan helper input/tampilan
├── ui_inventory.py         # TUI inventory dan mutasi stok
├── ui_penjualan.py         # TUI keranjang, pembayaran, struk, riwayat
├── requirements.txt
├── .gitignore
├── data/
│   ├── .gitkeep
│   └── furniture.db         # Otomatis dibuat, tidak masuk Git
├── docs/screenshots/        # Cuplikan output Rich
└── tests/                   # Pengujian model, database, dan terminal
```

Alur pemanggilan: `main → ui → service → repository → SQLite`.
Service menggunakan objek dari `models.py`. Model dan repository tidak mencetak
ke layar. Repository tidak melakukan commit sendiri; transaksi diatur service.

## Rancangan tujuh class utama

```mermaid
classDiagram
    direction TB

    class Furniture {
        -str kode
        -str nama
        -str kategori
        -int harga
        -bool aktif
        +ubah_detail(nama, kategori, harga)
        +nonaktifkan()
        +aktifkan()
    }
    class Inventory {
        -str kode_furniture
        -int stok
        +tambah_stok(jumlah)
        +kurangi_stok(jumlah, alasan)
    }
    class Penjualan {
        -str nomor
        -str tanggal
        -list items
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

Penjualan draft boleh kosong; penjualan lunas memiliki minimal satu item dan satu
pembayaran. Pembayaran disimpan bersama data penjualan, bukan di tabel terpisah.

| Class utama | Tanggung jawab |
| --- | --- |
| Furniture | Identitas produk, validasi nama/kategori/harga, status aktif |
| Inventory | Menjaga stok dan memvalidasi penambahan/pengurangan |
| Penjualan | Mengelola keranjang, total, dan status draft/lunas |
| ItemPenjualan | Menyimpan snapshot barang, harga, jumlah, dan subtotal |
| Pembayaran | Kontrak abstrak metode pembayaran |
| PembayaranTunai | Memvalidasi nominal tunai dan menghitung kembalian |
| PembayaranTransfer | Memvalidasi nominal transfer dan referensi |

Class pendukung di luar diagram domain: `POSService`, `FurnitureRepository`,
`InventoryRepository`, `PenjualanRepository`, serta custom exception.
Mutasi stok disimpan sebagai record dictionary; tidak ada class domain tambahan.

### Penerapan OOP

- **Encapsulation:** atribut private `__harga`, `__stok`, dan lainnya;
  `@property` serta `@harga.setter` pada Furniture. Stok hanya dibaca melalui
  property dan diubah melalui method yang tervalidasi.
- **Inheritance:** PembayaranTunai dan PembayaranTransfer mewarisi Pembayaran.
- **Polymorphism:** checkout memanggil `pembayaran.proses(total)` dengan perilaku
  sesuai jenis pembayaran, tanpa percabangan jenis pembayaran di service.
- **Abstraction:** Pembayaran menggunakan ABC dan `@abstractmethod` untuk
  `proses()` serta property `metode`. Atribut `_nominal` bersifat protected.

Custom exception meliputi `FurnitureError`, `ValidasiError`,
`BarangTidakDitemukanError`, `KodeDuplikatError`, `StokTidakCukupError`,
`PembayaranTidakValidError`, `PenyimpananError`, dan `InputDibatalkanError`.
Kesalahan SQLite dibungkus menjadi PenyimpananError; kode duplikat memiliki
exception tersendiri. TUI menangkap FurnitureError dan menampilkan pesan.

## Struktur basis data

| Tabel | Kolom utama dan hubungan |
| --- | --- |
| furniture | `kode TEXT PK`, `nama TEXT`, `kategori TEXT`, `harga INTEGER > 0`, `aktif INTEGER (0/1)` |
| inventory | `kode_furniture TEXT PK/FK → furniture.kode`, `stok INTEGER >= 0` |
| penjualan | `nomor TEXT PK`, `tanggal TEXT ISO 8601`, `status TEXT`, `total INTEGER`, `metode TEXT`, `nominal INTEGER`, `kembalian INTEGER`, `referensi TEXT nullable` |
| item_penjualan | `id INTEGER PK`, `nomor_penjualan TEXT FK`, `kode_furniture TEXT FK`, `nama_furniture TEXT`, `harga_satuan INTEGER`, `jumlah INTEGER` |
| mutasi_stok | `id INTEGER PK`, `kode_furniture TEXT FK`, `tanggal TEXT`, `jenis TEXT`, `jumlah INTEGER`, `keterangan TEXT`, `nomor_penjualan TEXT FK nullable` |

Jenis mutasi: MASUK, RUSAK, PENJUALAN. Jumlah selalu positif, jenis menentukan
arah perubahan. PRAGMA foreign_keys diaktifkan pada setiap koneksi. Query data
menggunakan placeholder `?`, bukan interpolasi input ke SQL. BEGIN IMMEDIATE
mengunci penulisan sebelum pemeriksaan stok dalam operasi yang mengubah data.
Definisi constraint dan indeks lengkap tersedia di `database.py`.

## Cuplikan fitur

Cuplikan berikut dirender dari output teks terminal Rich menggunakan data
demonstrasi di database sementara; data tersebut tidak dimasukkan ke database pengguna.

### Produk

![Daftar produk furniture](docs/screenshots/produk.png)

### Inventory dan riwayat stok

![Inventory dan mutasi stok](docs/screenshots/inventory.png)

### Struk penjualan

![Struk transaksi tunai](docs/screenshots/penjualan.png)

## Skenario tes manual pertama

1. Menu Produk → Tambah: `K001`, `Kursi Kayu`, `Kursi`, harga `150000`.
2. Menu Inventory → Tambah stok: `K001`, jumlah `5`, keterangan `Stok awal`, konfirmasi `y`.
3. Menu Inventory → Barang rusak: `K001`, jumlah `1`, keterangan `Kaki patah`, konfirmasi `y`.
4. Menu Penjualan → Tambah: `K001`, jumlah `2`. Total harus Rp300.000.
5. Bayar tunai `350000`, konfirmasi `y`. Kembalian harus Rp50.000.
6. Periksa inventory: tersisa `2`. Periksa riwayat: penjualan dan mutasi tercatat.
7. Tutup dan buka aplikasi; produk, stok, dan transaksi tetap tersedia.
8. Coba membeli melebihi stok atau membayar kurang; aplikasi harus menolak.

Untuk tes transfer, masukkan nominal pas dan referensi, lalu jawab `n` pada
konfirmasi dana masuk: transaksi belum disimpan dan stok tidak berkurang.

## Pengujian otomatis

```bash
source .venv/Scripts/activate
python -m unittest discover -s tests -v
```

Tes menggunakan direktori dan database sementara. Mencakup CRUD, query
berparameter, validasi model, ABC/overriding, inventory, pembayaran, rollback
checkout, harga historis, persistensi, dan alur terminal termasuk pembatalan.
Tidak membutuhkan dependency pengujian tambahan.

## Pembagian tugas kelompok

Isi nama asli sesuai kesepakatan kelompok. Tabel ini adalah pembagian yang
direncanakan, bukan bukti kontribusi yang sudah terjadi.

| Anggota | Fokus rencana |
| --- | --- |
| Anggota 1 / kamu (isi nama) | Backend: model, database, repository, service, exception |
| Anggota 2 (isi nama) | TUI produk dan inventory |
| Anggota 3 (isi nama) | Menu utama, TUI penjualan, pembayaran, riwayat |
| Bersama | Dokumentasi, pengujian integrasi, presentasi dan pemahaman OOP |

Versi ini dibuat dengan bantuan Codex untuk uji coba menyeluruh. Setiap anggota
tetap perlu memahami kode, mengerjakan kontribusi nyata pada branch sendiri,
dan menggabungkannya lewat pull request sesuai ketentuan UAS.

## Alur kontribusi GitHub

Gunakan satu repository kelompok, branch main untuk integrasi, serta satu branch
per anggota. Contoh membuat branch dari main setelah commit awal tersedia:

```bash
git switch main
git switch -c nama-anggota-dev
```

Setiap anggota melakukan commit pekerjaannya sendiri dan membuka pull request.
Jangan commit `.venv`, database lokal, cache, atau kredensial. Tidak ada commit
atau push otomatis dari pembuatan versi uji ini.

## Jadwal

Link repository dikumpulkan satu anggota melalui Online text LMS paling lambat
**25 Desember 2026 pukul 23.59 WITA**. Presentasi dan wawancara: **28 Desember 2026**.
