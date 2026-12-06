"""Jalankan python uji_praktikum.py. Semua perubahan data terjadi di direktori sementara."""
from contextlib import closing
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import shutil
import sqlite3

from openpyxl import load_workbook
import app as pos
import database
import init_db


def verify(root, samples):
    database.DATABASE_DIR = init_db.DATABASE_DIR = root
    database.DATABASE_PATH = init_db.DATABASE_PATH = root / "uji.db"
    pos.EXPORT_DIR = pos.BACKUP_DIR = root
    client = pos.app.test_client()
    results = []

    def check(name, condition, evidence):
        if not condition:
            raise AssertionError(name)
        results.append((name, evidence))
        print(f"LULUS | {name} | {evidence}")

    def get(path):
        response = client.get(path)
        assert response.status_code == 200
        return response.get_data(as_text=True)

    def post(path, data):
        response = client.post(path, data=data, follow_redirects=True)
        assert response.status_code == 200
        return response.get_data(as_text=True)

    def order(items, payment):
        return post("/kasir/checkout", {"items": items, "jumlah_bayar": payment})

    init_db.initialize_database()
    with closing(database.get_db_connection()) as db:
        def values(sql):
            return [tuple(r) for r in db.execute(sql)]

        def stock():
            return values("SELECT stok FROM produk WHERE id IN (1,2) ORDER BY id")

        def state():
            return (stock(), values("SELECT * FROM transaksi"), values("SELECT * FROM detail_transaksi"))

        counts = "SELECT (SELECT COUNT(*) FROM kategori), COUNT(*) FROM produk"
        check("Inisialisasi", values(counts) == [(5, 15)], "Database baru berisi 5 kategori dan 15 produk.")
        init_db.initialize_database()
        check("Seed berulang", values(counts) == [(5, 15)], "Jumlah tetap 5 kategori dan 15 produk.")
        form = dict(kode_produk="UJI", nama_produk="Beras uji", kategori_id=1, stok=10, harga=6000)
        post("/produk/tambah", form)
        assert "Beras uji" in get("/produk")
        duplicate = post("/produk/tambah", form)
        pid = values("SELECT id FROM produk WHERE kode_produk='UJI'")[0][0]
        form["nama_produk"] = "Beras premium"
        post(f"/produk/edit/{pid}", form)
        assert "Beras premium" in get("/produk")
        post(f"/produk/hapus/{pid}", {})
        check("CRUD produk", "Beras premium" not in get("/produk"), "Beras uji ditampilkan, diubah menjadi Beras premium, lalu dihapus.")
        check("Kode unik", "Kode duplikat" in duplicate and values(counts) == [(5, 15)], "Kode UJI kedua ditolak.")
        filtered = get("/produk?q=PRD&kategori=2&minimum=5000&maksimum=12000")
        check("Pencarian dan filter", all(n in filtered for n in ["Air Mineral","Americano"]) and "Kopi Susu" not in filtered and "Harga minimum melebihi" in get("/produk?minimum=5&maksimum=1"), "Kategori Minuman, Rp5.000–12.000 dan kata PRD menghasilkan Air Mineral dan Americano.")
        order("1:2,2:1", 50000)
        check("Transaksi multiproduk", values("SELECT total_harga,kembalian FROM transaksi") == [(42000,8000)] and len(state()[2]) == 2, "2 Kopi Susu dan 1 Americano. Total Rp42.000, kembali Rp8.000.")
        check("Pengurangan stok", stock() == [(28,), (24,)], "Kopi Susu 30 menjadi 28, Americano 25 menjadi 24.")
        original = state()
        check("Stok kurang", "tidak mencukupi" in order("1:29", 999999) and state() == original, "Permintaan 29 unit ditolak pada stok 28.")
        check("Pembayaran kurang", "pembayaran kurang" in order("1:1", 14999) and state() == original, "Rp14.999 ditolak untuk tagihan Rp15.000.")
        db.execute("""CREATE TRIGGER uji_gagal BEFORE INSERT ON detail_transaksi WHEN NEW.produk_id=2
                      BEGIN SELECT RAISE(ABORT, 'uji item kedua'); END""")
        check("Rollback", "uji item kedua" in order("1:1,2:1", 50000) and state() == original, "Gagal pada item kedua. Stok, header dan detail identik dengan keadaan awal transaksi.")
        db.execute("DROP TRIGGER uji_gagal")
        post("/produk/edit/1", dict(nama_produk="Kopi Susu Baru", kategori_id=2, harga=16000, stok=28))
        check("Riwayat harga dan nama", values("SELECT nama_produk,harga_satuan FROM detail_transaksi WHERE produk_id=1") == [("Kopi Susu",15000)] and "Kopi Susu Baru" not in get("/transaksi/1"), "Katalog berubah menjadi Rp16.000. Detail tetap Kopi Susu seharga Rp15.000.")
        response = client.get("/transaksi/export")
        book = load_workbook(BytesIO(response.data))
        recap = list(book["Rekap per Produk"].values)
        check("Ekspor Excel", len(book.sheetnames)==3 and recap[1][2:] == (2,30000) and recap[2][2:] == (1,12000), "Tiga worksheet terbaca. Rekap 3 unit dan Rp42.000.")
        empty = load_workbook(BytesIO(client.get("/transaksi/export?kode=TIDAKADA").data))
        assert empty["Rekap per Produk"]["A2"].value is None
        post("/backup/create", {})
        backup = next(root.glob("smartpos_backup*.db"))
        download = client.get("/backup/download/"+backup.name)
        assert download.data == backup.read_bytes()
        with closing(sqlite3.connect(backup)) as copy:
            check("Cadangan dan unduhan", copy.execute("PRAGMA integrity_check").fetchone()==("ok",) and copy.execute("SELECT total_harga FROM transaksi").fetchone()==(42000,), "Unduhan identik dengan salinan SQLite. Integritas ok, transaksi Rp42.000 tersedia.")
        for url in ["/","/produk","/kategori","/kasir","/transaksi","/transaksi/1","/backup","/produk/tambah","/produk/edit/1"]:
            get(url)
        ranking = get("/").split("Lima produk terlaris")[1]
        check("Navigasi dan dasbor", ranking.index("Kopi Susu Baru") < ranking.index("Americano"), "Sembilan halaman HTTP 200. Peringkat pertama 2 unit, kedua 1 unit.")
        if samples:
            samples.mkdir(exist_ok=True)
            (samples/"contoh_penjualan.xlsx").write_bytes(response.data)
            shutil.copy2(backup,samples/"contoh_cadangan.db")
            (samples/"hasil_uji.txt").write_text("\n".join(f"{i}. LULUS | {n} | {e}" for i,(n,e) in enumerate(results,1)),encoding="utf8")
        response.close()
        download.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--bukti",type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        verify(Path(folder),args.bukti)

