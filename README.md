# SmartPOS

Aplikasi kasir lokal berbahasa Indonesia untuk praktikum **Automation System**. Kasir dapat mengelola katalog, menerima pembayaran, memeriksa stok, menelusuri riwayat, mengekspor penjualan ke Excel, dan mengunduh cadangan SQLite. [Unduh laporan praktikum](Laporan%20SmartPOS.docx).

![Dasbor SmartPOS dengan ringkasan stok, pendapatan, dan peringkat produk](bukti/dasbor.png)

## Identitas praktikum

| Nama anggota | NIM |
| --- | --- |
| Ahmad Zulfa Aulia Rahman | 312310029 |
| Muhammad Hafidz Faujan | 312310136 |
| Ilham Maulana | 312310514 |


## Tiga fitur yang ditambahkan

| Fitur | Cara menggunakan dan membaca hasil |
| --- | --- |
| Rentang harga produk | Pada menu Produk, isi harga minimum, maksimum, atau keduanya. Kedua batas ikut dihitung. Pencarian kode atau nama, kategori, dan stok rendah dapat dipakai bersamaan. Backend memeriksa input dan urutan batas. |
| Lima produk terlaris | Dasbor mengurutkan produk berdasarkan total unit terjual sepanjang riwayat. Produk dengan jumlah unit sama diurutkan berdasarkan kode. Peringkat menampilkan nama katalog terkini. |
| Rekap per produk di Excel | Gunakan ekspor di Riwayat Transaksi. Selain ringkasan dan detail, lembar **Rekap per Produk** menampilkan kode, nama katalog, jumlah unit, dan pendapatan dari subtotal historis. Ketiga lembar mengikuti filter kode dan tanggal yang sama. |

## Menjalankan di VS Code

Siapkan Python 3. Buka folder yang berisi `app.py` melalui **File → Open Folder**, lalu buka **Terminal → New Terminal**. Di Windows PowerShell, jalankan:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe init_db.py
.\.venv\Scripts\python.exe app.py
```

Di macOS atau Linux:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python init_db.py
.venv/bin/python app.py
```

Buka **http://127.0.0.1:5000**. Inisialisasi membuat database lokal dengan 5 kategori dan 15 produk. Untuk sesi berikutnya cukup jalankan perintah terakhir. Hentikan server dengan Ctrl+C.

## Mencoba alur penjualan

1. Pada database baru, buka **Kasir**, pilih 2 Kopi Susu dan 1 Americano, lalu masukkan pembayaran 50000.
2. Simpan dan periksa detail transaksi. Totalnya Rp42.000 dan kembaliannya Rp8.000. Di **Produk**, stok kedua barang menjadi 28 dan 24.
3. Buka **Riwayat Transaksi**, cari kode penjualan tadi, lalu ekspor dan cocokkan jumlah di tiga worksheet.
4. Buka **Cadangan database**, buat cadangan, lalu unduh berkasnya.

## Struktur proyek dan database

| Lokasi | Peran |
| --- | --- |
| `app.py` | Route Flask, validasi, SQL, checkout, ekspor dengan openpyxl, dan cadangan |
| `schema.sql`, `init_db.py`, `database.py` | Definisi tabel dan indeks, seed berulang, serta koneksi sqlite3 dengan foreign key aktif |
| `templates/`, `static/` | Halaman Jinja2, Bootstrap 5, CSS, dan JavaScript untuk keranjang |
| `database/`, `exports/`, `backups/` | Database aktif dan keluaran lokal yang dibuat saat aplikasi digunakan |
| `uji_praktikum.py`, `bukti/` | Pengujian otomatis dan contoh hasil yang dapat diperiksa |

Ketiga pengembangan memakai empat tabel awal. Satu kategori memiliki banyak produk. Satu transaksi memiliki banyak detail, dan setiap detail mengacu pada satu produk. Harga disimpan sebagai INTEGER dalam Rupiah. Detail menyimpan jumlah, nama, harga satuan, dan subtotal saat penjualan. Foreign key menjaga agar penghapusan produk yang sudah terjual ditolak.

## SQL dan konsistensi transaksi

Pencarian katalog memakai INNER JOIN untuk mengambil nama kategori. Kondisi WHERE ditambahkan sesuai filter, sedangkan nilai pencarian LIKE dan harga dikirim melalui placeholder `?`. Pilihan ORDER BY berasal dari daftar yang ditetapkan aplikasi. Dasbor menggunakan query berikut:

```sql
SELECT p.nama_produk, SUM(d.jumlah) AS unit
FROM detail_transaksi d JOIN produk p ON p.id = d.produk_id
GROUP BY p.id
ORDER BY unit DESC, p.kode_produk
LIMIT 5;
```

Checkout membuka transaksi dengan `BEGIN IMMEDIATE`, membaca ulang harga dan stok, serta menghitung total di backend. Setelah pembayaran mencukupi, aplikasi menulis header dan detail lalu menjalankan `UPDATE produk SET stok = stok - ? WHERE id = ? AND stok >= ?`. Semua perubahan disahkan bersama. Ekspor memakai satu transaksi baca agar ringkasan, detail, dan rekap mencerminkan keadaan database yang sama.

## Pengujian dan bukti

Jalankan di terminal kedua dari folder proyek:

```powershell
.\.venv\Scripts\python.exe uji_praktikum.py
```

Di macOS atau Linux gunakan `.venv/bin/python uji_praktikum.py`. Skrip membuat database sementara, memanggil route melalui klien uji Flask, lalu memeriksa respons, isi SQLite, dan berkas unduhan. Hasil pengujian mencakup 14 skenario berikut.

| No. | Skenario | Hasil teramati |
| ---: | --- | --- |
| 1 | Inisialisasi | Database baru berisi 5 kategori dan 15 produk. |
| 2 | Seed berulang | Jumlah tetap 5 kategori dan 15 produk. |
| 3 | CRUD produk | Beras uji ditampilkan, diubah menjadi Beras premium, lalu dihapus. |
| 4 | Kode unik | Kode UJI kedua ditolak. |
| 5 | Pencarian dan filter | Kategori Minuman, Rp5.000–12.000 dan kata PRD menghasilkan Air Mineral dan Americano. |
| 6 | Transaksi multiproduk | 2 Kopi Susu dan 1 Americano. Total Rp42.000, kembali Rp8.000. |
| 7 | Pengurangan stok | Kopi Susu 30 menjadi 28, Americano 25 menjadi 24. |
| 8 | Stok kurang | Permintaan 29 unit ditolak pada stok 28. |
| 9 | Pembayaran kurang | Rp14.999 ditolak untuk tagihan Rp15.000. |
| 10 | Rollback | Gagal pada item kedua. Stok, header dan detail identik dengan keadaan awal transaksi. |
| 11 | Riwayat harga dan nama | Katalog berubah menjadi Rp16.000. Detail tetap Kopi Susu seharga Rp15.000. |
| 12 | Ekspor Excel | Tiga worksheet terbaca. Rekap 3 unit dan Rp42.000. |
| 13 | Cadangan dan unduhan | Unduhan identik dengan salinan SQLite. Integritas ok, transaksi Rp42.000 tersedia. |
| 14 | Navigasi dan dasbor | Sembilan halaman HTTP 200. Peringkat pertama 2 unit, kedua 1 unit. |

[Lihat hasil pengujian](bukti/hasil_uji.txt) · [Unduh contoh Excel](bukti/contoh_penjualan.xlsx) · [Unduh contoh cadangan SQLite](bukti/contoh_cadangan.db)

## Kendala dan solusi

- **Kode produk duplikat.** Constraint UNIQUE menolak penyimpanan dan antarmuka menampilkan pesan. Koneksi ditutup melalui finally agar penulisan berikutnya dapat berjalan.
- **Pembelian gagal di tengah proses.** Pengujian memicu kegagalan pada item kedua setelah item pertama diproses. Rollback mengembalikan stok dan membatalkan header serta detail yang telanjur ditulis.
- **Database belum terbentuk.** Jalankan init_db.py dari lingkungan Python proyek sebelum membuka aplikasi. Seed memakai INSERT OR IGNORE sehingga inisialisasi dapat diulang.

## Refleksi

1. **Mengapa harga disalin ke detail?** Harga katalog bisa berubah. Harga satuan historis menjaga total dan isi struk. Pengujian menunjukkan penjualan tetap Rp15.000 setelah harga katalog diperbarui menjadi Rp16.000.
2. **Apa perbedaan commit dan rollback?** Commit mengesahkan satu transaksi. Rollback membatalkan seluruh perubahan yang belum disahkan dalam transaksi tersebut.
3. **Mengapa memakai parameterized query?** Placeholder mengirim masukan sebagai nilai data. Nama produk yang mengandung tanda kutip tetap diproses sesuai isinya.
4. **Mengapa backend memeriksa stok?** Stok dapat berubah sejak keranjang dibuka. Backend memeriksa nilai terbaru saat transaksi tulis berlangsung dan memeriksa keberhasilan pengurangan stok.
5. **Apa manfaat INNER JOIN?** Katalog menampilkan produk bersama nama kategorinya. Ekspor menghubungkan tiap detail ke header untuk memperoleh kode dan tanggal transaksi.
6. **Apa risiko menyalin database aktif?** Perubahan bisa berlangsung saat penyalinan, dan data terbaru bisa berada di berkas WAL. SQLite Connection.backup() menghasilkan salinan konsisten.
7. **Fitur mana yang paling sulit?** Rekap Excel harus tetap sesuai dengan detail saat harga berubah atau periode difilter. Pengelompokan berdasarkan ID produk, penjumlahan subtotal historis, dan satu snapshot baca menyelesaikan persoalan tersebut.
8. **Apa yang diperlukan untuk banyak kasir?** Tambahkan identitas dan hak akses kasir, pencatatan aktivitas, serta pencegahan checkout ganda. Uji perebutan stok terakhir dan penanganan waktu tunggu kunci tulis.

Referensi praktikum: [Automate the Boring Stuff with Python, Bab 16](https://automatetheboringstuff.com/3e/chapter16.html).
