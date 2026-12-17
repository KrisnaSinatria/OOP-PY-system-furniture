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
| Kelola produk | Tambah, lihat, ubah, dan hapus produk |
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
- Hapus produk menghapus baris pada `furniture` dan `inventory`, termasuk jika stok masih ada.
  Penjualan, item penjualan, dan mutasi stok tetap tersimpan. Kode produk pada
  riwayat adalah snapshot teks, bukan foreign key ke tabel furniture.
  Nama dan harga di struk lama tidak berubah; riwayat stok per kode tetap dapat dibaca.
- Keranjang tidak mengurangi atau mereservasi stok. Stok diperiksa kembali saat checkout.
- Nama dan harga item disalin saat ditambahkan ke keranjang. Perubahan produk
  tidak mengubah item yang sudah ada ataupun transaksi lama.
- Tunai: nominal minimal sebesar total; aplikasi menghitung kembalian.
- Transfer: nominal harus pas, Kasir memeriksa dana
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

Gunakan satu repository kelompok, branch main untuk integrasi, serta satu branch
per anggota. Contoh membuat branch dari main setelah commit awal tersedia:

```bash
git switch main
git switch -c nama-anggota-dev
```

Branch anggota lain dibuat menggunakan nama masing-masing. Commit awal dan
branch anggota belum dibuat pada boilerplate ini. Jangan commit password,
virtual environment, atau database lokal.

Fitur status aktif/nonaktif produk sudah dihapus. Kolom `aktif` pada SQLite lama dipertahankan untuk kompatibilitas; aplikasi menampilkan semua produk tanpa memakainya.


Penghapusan produk dan inventory dilakukan dalam satu transaksi database.
Foreign key inventory ke furniture serta item/mutasi ke penjualan tetap berlaku.
Database lama disesuaikan otomatis saat startup tanpa menghapus data riwayat.
