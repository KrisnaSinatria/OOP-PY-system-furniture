# Sistem Furniture — POS Furniture

Laporan proyek kelompok Pemrograman Berorientasi Objek (PBO).
Repository: [OOP-PY-system-furniture](https://github.com/KrisnaSinatria/OOP-PY-system-furniture).

## A. Deskripsi aplikasi dan studi kasus

**POS Furniture** adalah aplikasi Point of Sale berbasis terminal untuk membantu
kasir toko furniture mengelola produk, persediaan, dan transaksi penjualan.
Aplikasi dibuat dengan Python menggunakan Rich untuk tampilan TUI dan SQLite
untuk penyimpanan data. Aplikasi digunakan oleh satu operator tanpa login.

Studi kasusnya adalah penjualan furniture ready stock dengan pembayaran langsung
lunas. Kasir mendaftarkan produk, mencatat stok masuk atau barang rusak,
memasukkan barang ke keranjang, menerima pembayaran, dan melihat riwayat.
Pembayaran tersedia dalam bentuk tunai dan transfer yang dikonfirmasi manual.


| Teknologi | Penggunaan |
| --- | --- |
| Python | Bahasa pemrograman dan penerapan OOP |
| Rich | Menu, tabel, panel, input, dan pesan terminal |
| SQLite melalui sqlite3 | Penyimpanan data lokal tanpa server terpisah |
| Git dan GitHub | Branch anggota, commit, pull request, dan integrasi pekerjaan |

## B. Daftar class, tanggung jawab, dan hubungan antar-class

### Diagram class utama

Diagram berikut menampilkan tujuh class utama yang diimplementasikan di
`models.py`. Class pendukung service, repository, dan exception dijelaskan
melalui teks di bawah diagram agar diagram domain tetap mudah dibaca.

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
        +metode()* str
        +proses(total)* int
    }

    class PembayaranTunai {
        +metode() str
        +proses(total) int
    }

    class PembayaranTransfer {
        +metode() str
        +proses(total) int
    }

    Furniture "1" -- "1" Inventory : memiliki persediaan
    Penjualan "1" *-- "0..*" ItemPenjualan : berisi
    ItemPenjualan ..> Furniture : menyalin data saat ditambahkan
    Penjualan ..> Pembayaran : menggunakan saat penyelesaian
    Pembayaran <|-- PembayaranTunai
    Pembayaran <|-- PembayaranTransfer
```

Tanda `-` menunjukkan atribut private, `#` protected, dan `+` publik. Atribut
private pada kode Python menggunakan awalan `__`; atribut protected menggunakan
awalan `_`. Tanda `*` pada method menunjukkan abstraksi. `metode` di kode
merupakan property, termasuk abstract property pada class Pembayaran.
Tanggal penjualan disimpan sebagai teks ISO 8601 dengan zona WITA (`+08:00`).

### Tanggung jawab class utama

| Class | Tanggung jawab |
| --- | --- |
| Furniture | Menyimpan kode, nama, kategori, dan harga; memvalidasi perubahan data produk melalui property dan method |
| Inventory | Menyimpan stok satu produk, menambah stok, dan menolak pengurangan yang menyebabkan stok negatif |
| Penjualan | Mengelola keranjang berstatus DRAFT, menghitung total, dan menyelesaikan penjualan menjadi LUNAS |
| ItemPenjualan | Menyimpan salinan kode, nama, harga satuan, dan jumlah barang pada transaksi; menghitung subtotal |
| Pembayaran | Menetapkan kontrak abstrak untuk nama metode dan pemrosesan pembayaran |
| PembayaranTunai | Memastikan nominal mencukupi dan menghitung kembalian |
| PembayaranTransfer | Memastikan nominal sama dengan total belanja; kembalian nol |

Satu produk memiliki satu inventory. Satu penjualan terdiri atas beberapa
ItemPenjualan; draft boleh kosong, tetapi checkout memerlukan minimal satu item.
Data produk disalin saat item ditambahkan agar perubahan harga/nama produk tidak
mengubah item yang sudah ada di keranjang atau struk lama. Item historis tetap
tersimpan ketika produk dihapus.

PembayaranTunai dan PembayaranTransfer mewarisi Pembayaran dan meng-override
`proses(total)`. POSService mengoordinasikan pemrosesan pembayaran, penyimpanan
penjualan, dan pengurangan stok. Data pembayaran disimpan pada tabel penjualan;
tidak ada tabel pembayaran terpisah.

### Class pendukung dan pemisahan layer

| Class | File | Tanggung jawab dan hubungan |
| --- | --- | --- |
| POSService | service.py | Mengoordinasikan model dan tiga repository untuk CRUD produk, inventory, keranjang, serta checkout; menentukan batas transaksi database |
| FurnitureRepository | repository.py | Menjalankan query berparameter untuk menyimpan, membaca, mengubah, dan menghapus produk; hasil baca dipetakan menjadi objek Furniture |
| InventoryRepository | repository.py | Menjalankan query inventory dan mutasi stok; hasil inventory tunggal dipetakan menjadi objek Inventory |
| PenjualanRepository | repository.py | Menyimpan penjualan beserta item dan membaca riwayat/detail transaksi |

Alur pemanggilan aplikasi adalah `main.py → ui_*.py → POSService → repository → SQLite`.
Service menggunakan class domain dari models.py. Model dan repository tidak
mencetak ke layar. Repository memakai koneksi yang sama dan tidak melakukan
commit sendiri, sehingga beberapa penulisan dapat dibatalkan bersama.

Class exception di `exceptions.py`:

| Class | Tanggung jawab |
| --- | --- |
| FurnitureError | Induk custom exception aplikasi, turunan Exception |
| ValidasiError | Menandai data atau tindakan yang tidak valid |
| BarangTidakDitemukanError | Menandai produk atau inventory yang tidak ditemukan |
| KodeDuplikatError | Menandai kode produk yang sudah dipakai |
| StokTidakCukupError | Menandai stok yang tidak mencukupi |
| PembayaranTidakValidError | Menandai pembayaran yang tidak sesuai total |
| PenyimpananError | Membungkus kesalahan SQLite agar dapat ditangani antarmuka |
| InputDibatalkanError | Menandai pembatalan formulir dengan /b |

Seluruh exception khusus tersebut mewarisi FurnitureError. TUI menangkap
FurnitureError dan menampilkan pesan yang dapat dibaca operator.

### Penerapan pilar OOP

- **Encapsulation:** Furniture menggunakan atribut private dan property dengan
  setter, misalnya `__harga`, `@property`, dan `@harga.setter`. Inventory
  menyediakan stok sebagai property baca saja; perubahan melalui method.
- **Inheritance:** PembayaranTunai dan PembayaranTransfer mewarisi Pembayaran.
- **Polymorphism:** pemanggilan `pembayaran.proses(total)` memiliki perilaku
  berbeda untuk tunai dan transfer melalui method overriding.
- **Abstraction:** Pembayaran menggunakan ABC serta `@abstractmethod` pada
  `proses()` dan property `metode`. `_nominal` merupakan atribut protected.

## C. Struktur basis data

Database SQLite disimpan di **`data/furniture.db`**. `database.py` menyediakan
koneksi, mengaktifkan foreign key, dan menyiapkan skema ketika aplikasi dimulai.
File database dan tabel dibuat otomatis jika belum tersedia. Penyesuaian skema
lama untuk aturan transfer dan riwayat produk juga dilakukan saat startup.

### Tabel furniture

| Kolom | Tipe | Keterangan |
| --- | --- | --- |
| kode | TEXT | Primary key, kode unik produk |
| nama | TEXT | Nama produk, wajib diisi |
| kategori | TEXT | Kategori produk, wajib diisi |
| harga | INTEGER | Harga rupiah, lebih besar dari nol |
| aktif | INTEGER | Kolom kompatibilitas versi lama, default 1; tidak digunakan oleh fitur aplikasi sekarang |

### Tabel inventory

| Kolom | Tipe | Keterangan |
| --- | --- | --- |
| kode_furniture | TEXT | Primary key sekaligus FK ke furniture.kode |
| stok | INTEGER | Stok saat ini, minimal nol |

### Tabel penjualan

| Kolom | Tipe | Keterangan |
| --- | --- | --- |
| nomor | TEXT | Primary key, nomor transaksi |
| tanggal | TEXT | Waktu transaksi dalam ISO 8601, zona WITA |
| status | TEXT | LUNAS; draft hanya berada di memori |
| total | INTEGER | Total belanja, lebih besar dari nol |
| metode | TEXT | TUNAI atau TRANSFER |
| nominal | INTEGER | Nominal diterima, minimal sebesar total |
| kembalian | INTEGER | Nominal dikurangi total; nol untuk transfer |
| referensi | TEXT, nullable | Kolom kompatibilitas riwayat lama; transfer baru tidak meminta atau mengisinya |

### Tabel item_penjualan

| Kolom | Tipe | Keterangan |
| --- | --- | --- |
| id | INTEGER | Primary key, autoincrement |
| nomor_penjualan | TEXT | FK ke penjualan.nomor |
| kode_furniture | TEXT | Salinan kode produk saat transaksi, bukan FK ke furniture |
| nama_furniture | TEXT | Salinan nama produk saat ditambahkan ke keranjang |
| harga_satuan | INTEGER | Salinan harga satuan, lebih besar dari nol |
| jumlah | INTEGER | Jumlah unit, lebih besar dari nol |

Kombinasi nomor_penjualan dan kode_furniture harus unik dalam satu penjualan.

### Tabel mutasi_stok

| Kolom | Tipe | Keterangan |
| --- | --- | --- |
| id | INTEGER | Primary key, autoincrement |
| kode_furniture | TEXT | Kode historis produk, bukan FK ke furniture |
| tanggal | TEXT | Waktu mutasi dalam ISO 8601, zona WITA |
| jenis | TEXT | MASUK, RUSAK, atau PENJUALAN |
| jumlah | INTEGER | Jumlah unit positif; jenis mutasi menentukan arah perubahan |
| keterangan | TEXT | Alasan perubahan stok |
| nomor_penjualan | TEXT, nullable | FK ke penjualan.nomor; wajib untuk PENJUALAN dan NULL untuk MASUK/RUSAK |

### Relasi dan konsistensi data

- furniture dan inventory berhubungan satu-ke-satu melalui kode produk.
- penjualan dan item_penjualan berhubungan satu-ke-banyak.
- penjualan dapat memiliki beberapa mutasi stok akibat penjualan.
- Kode produk pada item_penjualan dan mutasi_stok menjadi data historis tanpa
  FK ke tabel produk. Penghapusan produk tidak menghapus struk atau mutasi lama.
- Hapus produk menghapus baris furniture dan inventory dalam satu transaksi,
  termasuk jika masih ada stok. Baris penjualan, item, dan mutasi dipertahankan.
- Checkout menyimpan penjualan, detail item, pengurangan stok, dan mutasi dalam
  satu transaksi. Jika salah satu gagal, seluruh perubahan database di-rollback.
- Query yang menerima nilai pengguna memakai placeholder `?` dan parameter
  terpisah. Indeks disediakan untuk pencarian mutasi dan item menurut kode produk.

## D. Daftar fitur dan tangkapan tampilan

Cuplikan di bawah menampilkan keluaran aplikasi Rich pada data demonstrasi di
database sementara. Keluaran terminal dirender menjadi PNG agar dapat dibaca
di GitHub; data demo tidak dimasukkan ke database operasional kelompok.

### Menu utama

Menu utama berulang sampai operator memilih `0`. Menu menghubungkan pengelolaan
produk, inventory, transaksi penjualan, dan riwayat penjualan.

![Menu utama POS Furniture](docs/screenshots/menu-utama.png)

### Pengelolaan produk

CRUD produk meliputi tambah, lihat, ubah nama/kategori/harga, dan hapus produk.
Kode unik tidak dapat diganti; produk baru memiliki stok nol. Tidak ada menu
aktif/nonaktif. Hapus produk juga menghapus inventory tanpa menghapus riwayat.

![Daftar produk furniture](docs/screenshots/produk.png)

### Inventory

Operator dapat melihat stok, menambahkan stok masuk, mencatat barang rusak,
serta membaca seluruh mutasi atau mutasi per kode produk. Jumlah harus positif
dan stok tidak boleh menjadi negatif. Riwayat kode yang produknya sudah dihapus
tetap dapat dicari.

![Inventory dan riwayat mutasi stok](docs/screenshots/inventory.png)

### Transaksi dan pembayaran

Keranjang mendukung penambahan barang, perubahan jumlah, penghapusan item,
perhitungan subtotal/total, dan pembatalan. Keranjang belum mengurangi stok;
stok diperiksa kembali dan dikurangi ketika checkout berhasil.

- Tunai: nominal harus mencukupi, kemudian kembalian dihitung otomatis.
- Transfer: nominal harus pas tanpa input referensi. Kasir memeriksa dana masuk
  pada rekening toko dan mengonfirmasi di terminal; aplikasi tidak terhubung ke bank.
- Pembayaran belum dikonfirmasi atau pembatalan tidak mengurangi stok.

![Keranjang dan menu transaksi](docs/screenshots/transaksi.png)

### Riwayat dan struk

Transaksi lunas tersimpan dan dapat dilihat kembali bersama detail item,
metode pembayaran, nominal, serta kembalian. Nama dan harga historis tetap
tersedia setelah data produk diubah atau dihapus.

![Struk dari riwayat penjualan](docs/screenshots/riwayat.png)

Pada formulir, `/b` membatalkan input. Input wajib yang kosong diminta ulang.
Opsi `0` mengembalikan operator ke menu sebelumnya; Ctrl+C mengakhiri aplikasi.
Keranjang yang belum dibayar tidak disimpan ketika aplikasi ditutup.

## E. Pembagian tugas dan kontribusi anggota

Pembagian berikut merangkum kontribusi yang tercatat melalui author commit dan
file yang berubah pada repository, termasuk perubahan yang saling melengkapi.

| Anggota | Branch | Kontribusi yang tercatat |
| --- | --- | --- |
| Krisna — KrisnaSinatria | krisna-dev | Persiapan proyek dan dependency, integrasi melalui pull request, dokumentasi, revisi backend, penghapusan referensi transfer, serta penyesuaian fitur produk |
| Hisam — hisyamzakki | hisam-dev | TUI Rich pada ui_produk.py, ui_inventory.py, ui_penjualan.py; implementasi awal repository.py dan service.py; penyesuaian menu produk/inventory |
| Nara — narajanuarta-jpg | nara-dev | models.py beserta class domain, main.py dan exceptions.py, skema tabel pada database.py, serta diagram class di README |


## F. Instalasi dan cara menjalankan

### Persyaratan

- Python 3.10 atau lebih baru; versi yang digunakan pada pengembangan adalah Python 3.10.
- Git untuk clone repository.
- Git Bash pada Windows untuk perintah di bawah.
- Dependency aplikasi: Rich, dengan versi tercatat pada requirements.txt.

SQLite tersedia melalui modul sqlite3 bawaan Python. Tidak diperlukan server
MySQL atau mysql-connector-python untuk menjalankan proyek ini.

### Instalasi dari repository

```bash
git clone https://github.com/KrisnaSinatria/OOP-PY-system-furniture.git
cd OOP-PY-system-furniture
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
python main.py
```

Untuk macOS/Linux, ganti perintah aktivasi dengan:

```bash
source .venv/bin/activate
```

### Menjalankan kembali

Dari folder proyek yang sudah memiliki virtual environment dan dependency:

```bash
source .venv/Scripts/activate
python main.py
```

Atau jalankan Python virtual environment secara langsung pada Git Bash Windows:

```bash
./.venv/Scripts/python.exe main.py
```

Gunakan interpreter Python yang sama untuk instalasi dependency dan menjalankan
aplikasi agar Rich ditemukan. Untuk menonaktifkan virtual environment:

```bash
deactivate
```

### Database dan percobaan pertama

File default adalah data/furniture.db relatif terhadap folder proyek.
Database tidak ikut repository; file dan tabel dibuat otomatis saat startup.
Untuk memakai file percobaan terpisah:

```bash
python main.py --db data/percobaan.db
```

Alur percobaan:

1. Tambahkan produk K001, Kursi Kayu, kategori Kursi, harga 150000.
2. Pada Inventory, tambahkan stok 5 dengan keterangan Stok awal.
3. Buat penjualan, tambahkan K001 sebanyak 2, lalu bayar tunai 350000.
4. Total Rp300.000, kembalian Rp50.000, dan sisa stok 3.
5. Buka riwayat untuk melihat struk; tutup dan buka aplikasi untuk memeriksa persistensi.
6. Jika produk dihapus, daftar produk/inventory tidak lagi memuatnya, tetapi
   struk serta mutasi sebelumnya tetap dapat dibaca.

DB Browser for SQLite dapat dipakai untuk membuka data/furniture.db dan melihat
tabel/data. Aplikasi tidak memerlukan DB Browser agar koneksinya berjalan.

### Struktur folder

```text
OOP-PY-system-furniture/
├── README.md
├── requirements.txt
├── .gitignore
├── main.py                 # Menu utama dan inisialisasi aplikasi
├── models.py               # Tujuh class utama dan validasi objek
├── database.py             # Koneksi, skema, dan penyesuaian database lama
├── repository.py           # Query SQL dan pemetaan data
├── service.py              # Aturan bisnis dan transaksi
├── exceptions.py           # Custom exception
├── ui_produk.py            # Menu produk dan helper input/tampilan
├── ui_inventory.py         # Menu stok dan mutasi
├── ui_penjualan.py         # Keranjang, pembayaran, struk, riwayat
├── data/
│   ├── .gitkeep
│   └── furniture.db        # Dibuat otomatis; tidak masuk Git
└── docs/
    └── screenshots/        # Cuplikan tampilan untuk laporan
```

