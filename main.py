import getpass
import hashlib
import os
import re
import sys
from datetime import date, datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIR_DATA = os.path.join(BASE_DIR, "data")
DIR_STRUK = os.path.join(BASE_DIR, "struk")
DIR_LAPORAN = os.path.join(BASE_DIR, "laporan")

PEMISAH = "|"
KARAKTER_TERLARANG = ("|", "│")
LEBAR = 42
MAKS_LOGIN = 3
PERAN = ("admin", "kasir", "gudang")
ALASAN_KELUAR = ("RUSAK", "KADALUARSA", "RETUR", "LAINNYA")

# password baru disimpan sebagai hash SHA-256 (hashlib).
# Password lama berupa teks biasa (data contoh) tetap bisa dipakai login.
PAKAI_HASH = True

SKEMA = {
    "pengguna": ["username", "password", "nama", "peran", "status"],
    "barang": ["kode", "nama", "kategori", "harga", "stok", "stok_min"],
    "transaksi": ["no", "tanggal", "waktu", "kasir", "total", "bayar", "kembalian"],
    "detail": ["no", "kode", "nama", "harga", "jumlah", "subtotal"],
    "masuk": ["id", "tanggal", "kode", "jumlah", "pemasok", "petugas"],
    "keluar": ["id", "tanggal", "kode", "jumlah", "alasan", "keterangan", "petugas"],
}
NAMA_FILE = {
    "pengguna": "pengguna.txt",
    "barang": "barang.txt",
    "transaksi": "transaksi.txt",
    "detail": "detail_transaksi.txt",
    "masuk": "barang_masuk.txt",
    "keluar": "barang_keluar.txt",
    "beli": "harga_beli.txt"
}
FILE_LOG = "log_aktivitas.txt"
KOLOM_ANGKA = {"harga", "stok", "stok_min", "total", "bayar", "kembalian",
               "jumlah", "subtotal", "harga_beli"}
db = {tabel: [] for tabel in SKEMA} 

def path_data(nama_file):
    return os.path.join(DIR_DATA, nama_file)

def siapkan_folder_dan_file():
    """Buat folder dan data file yang belum ada."""
    for folder in (DIR_DATA, DIR_STRUK, DIR_LAPORAN):
        os.makedirs(folder, exist_ok=True)
    for nama_file in list(NAMA_FILE.values()) + [FILE_LOG]:
        if not os.path.exists(path_data(nama_file)):
            open(path_data(nama_file), "w", encoding="utf-8").close()

def muat(tabel):
    """Baca satu file data menjadi list of dict. Baris rusak dilewati."""
    kolom = SKEMA[tabel]
    nama_file = NAMA_FILE[tabel]
    hasil = []
    with open(path_data(nama_file), "r", encoding="utf-8-sig") as f:
        for no_baris, baris in enumerate(f, start=1):
            baris = baris.strip()
            if not baris:
                continue
            bagian = baris.split(PEMISAH)
            if len(bagian) != len(kolom):
                print(f"[PERINGATAN] {nama_file} baris {no_baris} dilewati (jumlah kolom salah).")
                continue
            try:
                rekam = {k: (int(v) if k in KOLOM_ANGKA else v.strip())
                         for k, v in zip(kolom, bagian)}
            except ValueError:
                print(f"[PERINGATAN] {nama_file} baris {no_baris} dilewati (angka tidak valid).")
                continue
            hasil.append(rekam)
    return hasil

def simpan(tabel):
    kolom = SKEMA[tabel]
    path = path_data(NAMA_FILE[tabel])
    sementara = path + ".tmp"
    with open(sementara, "w", encoding="utf-8", newline="\n") as f:
        for rekam in db[tabel]:
            f.write(PEMISAH.join(str(rekam[k]) for k in kolom) + "\n")
    os.replace(sementara, path)

def muat_semua():
    for tabel in SKEMA:
        db[tabel] = muat(tabel)

def tulis_teks(path, daftar_baris):
    """Simpan list string ke file teks (untuk struk dan laporan)."""
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(daftar_baris) + "\n")

def catat_log(username, aksi):
    path = path_data(FILE_LOG)
    if os.path.getsize(path) > 0: 
        with open(path, "rb") as f:
            f.seek(-1, os.SEEK_END)
            akhir = f.read(1)
        if akhir != b"\n":
            with open(path, "ab") as f:
                f.write(b"\n")
    sekarang = datetime.now()
    aksi = aksi.replace(PEMISAH, "/")
    with open(path, "a", encoding="utf-8", newline="\n") as f:
         f.write(f"{sekarang:%Y-%m-%d}{PEMISAH}{sekarang:%H:%M:%S}{PEMISAH}{username}{PEMISAH}{aksi}\n")

def angka(n):
    return f"{n:,}".replace(",", ".")

def rupiah(n):
    return "Rp " + angka(n)

def tanggal_hari_ini():
    return datetime.now().strftime("%Y-%m-%d")

def tampil_tanggal(iso):
    """YYYY-MM-DD --> DD-MM-YYY."""
    try:
        return datetime.strptime(iso, "%Y-%m-%d").strftime("%d-%m-%Y")
    except ValueError:
        return iso

def kiri_kanan(kiri, kanan, lebar=LEBAR):
    return kiri + " " * max(1, lebar - len(kiri) - len(kanan)) + kanan

def format_tabel(kepala, baris, rata=None):
    """Return list baris teks untuk tabel dengan kolom rata."""
    rata = rata or ["<"] * len(kepala)
    baris = [[str(sel) for sel in b] for b in baris]
    lebar = [max([len(kepala[i])] + [len(b[i]) for b in baris])
             for i in range(len(kepala))]

    def satu_baris(sel):
        return " | ".join(f"{s:{r}{w}}" for s, r, w in zip(sel, rata, lebar))
    garis = "-+-".join("-" * w for w in lebar)
    return [satu_baris(kepala), garis] + [satu_baris(b) for b in baris]

def cetak(daftar_baris):
    for baris in daftar_baris:
        print(baris)

def input_teks(pesan, default=None):
    """Teks wajib diisi dan tidak boleh mengandung karakter |."""
    while True:
        teks = input(pesan).strip()
        if not teks:
            print("Input tidak boleh kosong.")
            continue
        if any(k in teks for k in KARAKTER_TERLARANG):
            print("Input tidak boleh mengandung karakter | .")
            continue
        return teks

def input_angka(pesan, minimum=0, boleh_batal=False, default=None):
    while True:
        teks = input(pesan).strip()
        if boleh_batal and teks.lower() == "batal":
            return None
        if not teks:
            print("Input tidak boleh kosong.")
            continue
        if not re.fullmatch(r"[+-]?\d+", teks, re.ASCII):
            print("Input harus berupa angka bulat (bukan huruf).")
            continue
        nilai = int(teks)
        if nilai < minimum:
            print("Angka harus lebih dari 0." if minimum == 1
                  else f"Angka tidak boleh kurang dari {minimum}.")
            continue
        return nilai

def input_pilihan(pesan, valid, default=None, nomor=False):
    peta = {str(v).upper(): v for v in valid}
    if nomor:
        peta.update({str(i): v for i, v in enumerate(valid, start=1)})
    while True:
        teks = input(pesan).strip().upper()
        if not teks and default is not None:
            return default
        if teks in peta:
            return peta[teks]
        print("Pilihan tidak valid. Pilih salah satu: " + ", ".join(str(v) for v in valid))

def input_tanggal(pesan):
    """Tanggal DD-MM-YYYY --> dikembalika sebagai YYYY-MM-DD."""
    while True:
        teks = input(pesan).strip()
        if not teks:
            print("Tanggal tidak boleh kosong.")
            continue
        try:
            return datetime.strptime(teks, "%d-%m-%Y").strftime("%Y-%m-%d")
        except ValueError:
            print("Format tanggal salah. Gunakan DD-MM-YYYY, contoh 04-11-2026.")

def input_rentang_tanggal():
    while True:
        awal = input_tanggal("Tanggal awal  (DD-MM-YYYY): ")
        akhir = input_tanggal("Tanggal akhir (DD-MM-YYYY): ")
        if awal > akhir:
            print("Tanggal awal tidak boleh lebih besar dari tanggal akhir. Ulangi.")
            continue
        return awal, akhir

def konfirmasi(pesan, default=True):
    """Tanya y/t. Tekan Enter = pilihan default (Y)."""
    pilihan = "(Y/t)" if default else "(y/T)"
    while True:
        jawab = input(f"{pesan} {pilihan}: ").strip().lower()
        if jawab == "":
            return default
        if jawab in ("y", "ya"):
            return True
        if jawab in ("t", "tidak"):
            return False
        print("Jawab dengan 'y' atau 't'.")

def input_password_baru(pesan="Password baru (min. 6 karakter): ", ulang=False):
    while True:
        pw = getpass.getpass(pesan)
        if len(pw) < 6:
            print("Password minimal 6 karakter.")
            continue
        if getpass.getpass("Ulangi password: ") != pw:
            print("Password tidak sama. Ulangi.")
            continue
        return pw
    
def input_jumlah(pesan, tersedia, default=None):
    """Jumlah > 0 dan tidak melebihi 'tersedia'. Ketik 'batal' -> None."""
    while True:
        jumlah = input_angka(pesan, 1, boleh_batal=True)
        if jumlah is None:
            return None
        if jumlah > tersedia:
            print(f"Stok tidak cukup. Stok tersedia: {tersedia}.")
            continue
        return jumlah

# ======================================================================
# MENU
# ======================================================================
def jalankan_menu(judul, items, teks_kembali="Kembali", sebelum=None):
    """items = list of (teks, fungsi). 0 = kembali."""
    nomor = {str(i): fungsi for i, (_, fungsi) in enumerate(items, start=1)}
    while True:
        if sebelum:
            sebelum()
        print(f"\n{judul}")
        for i, (teks, _) in enumerate(items, start=1):
            print(f"{i}. {teks}")
        print(f"0. {teks_kembali}")
        pilih = input("Pilih menu: ").strip()
        if pilih == "0":
            return
        if pilih in nomor:
            nomor[pilih]()
        else:
            print("Pilihan menu tidak valid.")


#password & pengguna
def hash_password(pw):
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

def format_password_simpan(pw):
    return hash_password(pw) if PAKAI_HASH else pw

def cocok_password(tersimpan, masukan):
    """Cocokkan password (mendukung hash SHA-256 maupun teks biasa)."""
    if re.fullmatch(r"[0-9a-f]{64}", tersimpan.lower()):
        return tersimpan.lower() == hash_password(masukan)
    return tersimpan == masukan

def cari_pengguna(username):
    for u in db["pengguna"]:
        if u["username"] == username:
            return u
    return None

def jumlah_admin_aktif():
    return sum(1 for u in db["pengguna"] if u["peran"] == "admin" and u["status"] == "aktif")

def pastikan_ada_pengguna():
    if not db["pengguna"]:
        db["pengguna"].append({"username": "admin", "password": format_password_simpan("admin123"),
                               "nama": "Administrator SMK MART", "peran": "admin",
                               "status": "aktif"})
        simpan("pengguna")
        print("Belum ada pengguna. Akun awal dibuat: admin / admin123")

def login():
    """Return data pengguna, atau None bila salah 3 kali."""
    print("\n=== LOGIN SMK MART ===")
    for percobaan in range(1, MAKS_LOGIN + 1):
        username = input("Username : ").strip().lower()
        password = getpass.getpass("Password : ")
        user = cari_pengguna(username)
        sisa = f"(percobaan {percobaan} dari {MAKS_LOGIN})"
        if not user or not cocok_password(user["password"], password):
            print(f"Username atau password salah. {sisa}")
        elif user["status"] != "aktif":
            print(f"Akun nonaktif, tidak bisa login. Hubungi admin. {sisa}")
        else:
            return user
    print("Akses ditolak. Salah login 3 kali, program berhenti.")
    return None

def pilih_pengguna(pesan):
    """Tampilkan daftar pengguna lalu minta username. Enter = batal -> None."""
    daftar_pengguna()
    while True:
        teks = input(f"{pesan} (Enter = batal): ").strip().lower()
        if not teks:
            return None
        user = cari_pengguna(teks)
        if user:
            return user
        print("Username tidak ditemukan.")

def daftar_pengguna():
    print("\nDAFTAR PENGGUNA")
    baris = [[u["username"], u["nama"], u["peran"], u["status"]] for u in db["pengguna"]]
    cetak(format_tabel(["Username", "Nama lengkap", "Peran", "Status"], baris))

def tambah_pengguna(admin):
    print("\nTAMBAH PENGGUNA")
    while True:
        username = input_teks("Username      : ").lower()
        if " " in username:
            print("Username tidak boleh mengandung spasi.")
        elif cari_pengguna(username):
            print("Username sudah dipakai. Cari yang lain.")
        else:
            break
    nama = input_teks("Nama lengkap  : ")
    password = input_password_baru("Password (min. 6 karakter): ")
    peran = input_pilihan("Peran (admin/kasir/gudang): ", PERAN)
    db["pengguna"].append({"username": username, "password": format_password_simpan(password),
                           "nama": nama, "peran": peran, "status": "aktif"})
    simpan("pengguna")
    catat_log(admin["username"], f"TAMBAH PENGGUNA {username} {peran}")
    print(f"Pengguna '{username}' berhasil ditambahkan sebagai {peran}.")

def ubah_pengguna(admin):
    target = pilih_pengguna("Username yang diubah")
    if target is None:
        print("Dibatalkan.")
        return
    nama = input_teks("Nama lengkap baru : ")
    peran = input_pilihan("Peran baru (admin/kasir/gudang): ", PERAN)
    if (target["peran"] == "admin" and target["status"] == "aktif"
            and peran != "admin" and jumlah_admin_aktif() <= 1):
        print("Ditolak. Ini satu-satunya admin aktif, perannya tidak boleh diubah.")
        return
    target["nama"], target["peran"] = nama, peran
    simpan("pengguna")
    catat_log(admin["username"], f"UBAH PENGGUNA {target['username']} {peran}")
    print("Data pengguna berhasil diubah.")

def ubah_status_pengguna(admin):
    target = pilih_pengguna("Username yang diaktifkan/dinonaktifkan")
    if target is None:
        print("Dibatalkan.")
        return
    if target["status"] == "aktif":
        if target["username"] == admin["username"]:
            print("Ditolak. Akun yang sedang dipakai tidak boleh dinonaktifkan.")
            return
        if target["peran"] == "admin" and jumlah_admin_aktif() <= 1:
            print("Ditolak. Minimal harus ada satu admin aktif.")
            return
        target["status"] = "nonaktif"
    else:
        target["status"] = "aktif"
    simpan("pengguna")
    catat_log(admin["username"], f"STATUS PENGGUNA {target['username']} {target['status']}")
    print(f"Akun '{target['username']}' sekarang {target['status']}.")

def reset_password(admin):
    target = pilih_pengguna("Username yang di-reset passwordnya")
    if target is None:
        print("Dibatalkan.")
        return
    target["password"] = format_password_simpan(input_password_baru())
    simpan("pengguna")
    catat_log(admin["username"], f"RESET PASSWORD {target['username']}")
    print(f"Password '{target['username']}' berhasil di-reset.")

def ganti_password(user):
    print("\nGANTI PASSWORD")
    if not cocok_password(user["password"], getpass.getpass("Password lama : ")):
        print("Password lama salah.")
        return
    user["password"] = format_password_simpan(input_password_baru(ulang=True))
    simpan("pengguna")
    catat_log(user["username"], "GANTI PASSWORD")
    print("Password berhasil diganti.")

def kelola_pengguna(admin):
    jalankan_menu("KELOLA PENGGUNA", [
        ("Tambah pengguna", lambda: tambah_pengguna(admin)),
        ("Daftar pengguna", daftar_pengguna),
        ("Ubah nama dan peran", lambda: ubah_pengguna(admin)),
        ("Aktifkan / nonaktifkan akun", lambda: ubah_status_pengguna(admin)),
        ("Reset password", lambda: reset_password(admin)),
    ])

def normalisasi_kode(teks):
    """'brg1' -> 'BRG1', '1' -> 'BRG001'."""
    teks = teks.strip().upper()
    if teks.isdigit():
        return f"BRG{int(teks):03d}"
    return teks


def cari_kode(kode):
    for b in db["barang"]:
        if b["kode"] == kode:
            return b
    return None


def nama_barang(kode):
    b = cari_kode(kode)
    return b["nama"] if b else "(barang dihapus)"

def buat_id(awalan, tabel, kunci):
    """BRG001, TRX001, MSK001, KLR001 ... berurutan dari data terakhir."""
    terbesar = 0
    for rekam in db[tabel]:
        nilai = rekam[kunci]
        if nilai.startswith(awalan) and nilai[len(awalan):].isdigit():
            terbesar = max(terbesar, int(nilai[len(awalan):]))
    return f"{awalan}{terbesar + 1:03d}"

def status_stok(b):
    if b["stok"] == 0:
        return "HABIS"
    if b["stok"] <= b["stok_min"]:
        return "MINIMUM"
    return "AMAN"

def pilih_barang(pesan="Kode barang"):
    """Minta kode barang sampai ketemu. Enter = batal -> None."""
    while True:
        teks = input(f"{pesan} (Enter = batal): ").strip()
        if not teks:
            return None
        kode = normalisasi_kode(teks)
        b = cari_kode(kode)
        if b:
            return b
        print(f"Barang dengan kode {kode} tidak ditemukan.")

def cari_barang(kata):
    """Cari berdasarkan kode atau sebagian nama (tidak peka huruf besar-kecil)."""
    kata = kata.strip().lower()
    return [b for b in db["barang"] if kata in b["kode"].lower() or kata in b["nama"].lower()]

def tabel_barang(daftar, peran):
    """Tabel barang. Admin dan gudang melihat stok minimum, status, dan tanda ⚠️."""
    if not daftar:
        print("Tidak ada data barang.")
        return
    kepala = ["Kode", "Nama", "Kategori", "Harga jual", "Stok"]
    rata = ["<", "<", "<", ">", ">"]
    if peran != "kasir":
        kepala += ["Min", "Status"]
        rata += [">", "<"]
    baris = []
    for b in daftar:
        sel = [b["kode"], b["nama"], b["kategori"], rupiah(b["harga"]), b["stok"]]
        if peran != "kasir":
            sel += [b["stok_min"], status_stok(b)]
        baris.append(sel)
    hasil = format_tabel(kepala, baris, rata)
    if peran != "kasir":
        tanda = ["  ", "  "] + ["⚠️ " if status_stok(b) != "AMAN" else "  " for b in daftar]
        hasil = [t + h for t, h in zip(tanda, hasil)]
    cetak(hasil)
    if peran != "kasir" and any(status_stok(b) != "AMAN" for b in daftar):
        print("\nKeterangan:\n⚠️ : Stok hampir habis atau habis!")


def cari_barang_menu(peran):
    kata = input_teks("Kata kunci (kode atau nama): ")
    hasil = cari_barang(kata)
    if not hasil:
        print(f"Tidak ada barang yang cocok dengan '{kata}'.")
        return
    print(f"\nDitemukan {len(hasil)} barang:")
    tabel_barang(hasil, peran)

def filter_kategori_menu(peran):
    kategori = sorted({b["kategori"] for b in db["barang"]})
    if not kategori:
        print("Belum ada barang.")
        return
    print("Kategori tersedia: " + ", ".join(kategori))
    pilih = input_teks("Kategori yang dicari: ").lower()
    hasil = [b for b in db["barang"] if b["kategori"].lower() == pilih]
    if not hasil:
        print(f"Tidak ada barang pada kategori '{pilih}'.")
        return
    tabel_barang(hasil, peran)

KRITERIA_URUT = {"1": ("kode", "Kode"), "2": ("nama", "Nama"), "3": ("harga", "Harga jual")}


def urutkan_barang(daftar, kriteria, turun):
    return sorted(daftar, key=lambda b: b[kriteria].lower() if kriteria == "nama" else b[kriteria],
                  reverse=turun)


def lihat_barang_urut(peran):
    """Daftar barang + pilihan urut, contoh: 1A, 2Z, 3a."""
    if not db["barang"]:
        print("Belum ada barang.")
        return
    kriteria, turun = "kode", False
    while True:
        nama = next(n for k, n in KRITERIA_URUT.values() if k == kriteria)
        print(f"\nDAFTAR BARANG (urut {nama}, {'Z-A' if turun else 'A-Z'})")
        tabel_barang(urutkan_barang(db["barang"], kriteria, turun), peran)
        print("\nUrutkan: 1. Kode  2. Nama  3. Harga jual")
        print("         A. Ascending (A-Z)  Z. Descending (Z-A)")
        s = input("Contoh 1A atau 2z (Enter = selesai): ").strip().upper()
        if not s:
            return
        if s[0] in KRITERIA_URUT and s[1:] in ("", "A", "Z"):
            kriteria, turun = KRITERIA_URUT[s[0]][0], s[1:] == "Z"
        else:
            print("Format salah. Contoh: 1A, 2Z, 3a")



def menu_lihat_cari(peran):
    jalankan_menu("LIHAT DAN CARI BARANG", [
        ("Lihat semua barang (bisa diurutkan)", lambda: lihat_barang_urut(peran)),
        ("Cari berdasarkan kode atau nama", lambda: cari_barang_menu(peran)),
        ("Filter berdasarkan kategori", lambda: filter_kategori_menu(peran)),
    ])
def harga_beli(kode):
    """Harga beli dari harga_beli.txt (0 = belum diisi)."""
    for r in db["beli"]:
        if r["kode"] == kode:
            return r["harga_beli"]
    return 0


def atur_harga_beli(kode, nilai):
    for r in db["beli"]:
        if r["kode"] == kode:
            r["harga_beli"] = nilai
            break
    else:
        db["beli"].append({"kode": kode, "harga_beli": nilai})
    simpan("beli")

def tambah_barang(admin):
    print("\nTAMBAH BARANG")
    kode = buat_id("BRG", "barang", "kode")
    print(f"Kode barang : {kode}")
    nama = input_teks("Nama barang          : ")
    kategori = input_teks("Kategori            : ")
    harga = input_angka("Harga (Rp)          : ", 1)
    beli = input_angka("Harga beli (Enter = lewati): ", 0, default=0)
    stok_min = input_angka("Stok minimum (Enter = 5): ", 0, default=5)
    db["barang"].append({"kode": kode, "nama": nama, "kategori": kategori,
                         "harga": harga, "stok": 0, "stok_min": stok_min})
    simpan("barang")
    if beli > 0:
        atur_harga_beli(kode, beli)
    catat_log(admin["username"], f"TAMBAH BARANG {kode}")
    print(f"Barang {kode} ditambahkan. Stok awal 0 (isi lewat Barang Masuk di menu gudang).")

def ubah_barang(admin):
    print("\nUBAH BARANG")
    tabel_barang(db["barang"], "admin")
    b = pilih_barang("Kode barang yang diubah")
    if b is None:
        print("Dibatalkan.")
        return
    print("Ubah: 1. Nama  2. Kategori  3. Harga  4. Stok minimum  0. Batal")
    pilih = input_pilihan("Pilih: ", ("0", "1", "2", "3", "4"))
    if pilih == "1":
        kolom, baru = "nama", input_teks("Nama baru       : ")
    elif pilih == "2":
        kolom, baru = "kategori", input_teks("Kategori baru   : ")
    elif pilih == "3":
        kolom, baru = "harga", input_angka("Harga baru (Rp) : ", 1)
    elif pilih == "4":
        kolom, baru = "stok_min", input_angka("Stok minimum baru: ", 0)
    elif pilih == "5":
        lama = harga_beli(b["kode"])
        baru = input_angka("Harga beli baru (Rp) : ", 1)
        atur_harga_beli(b["kode"], baru)
        catat_log(admin["username"], f"UBAH BARANG {b['kode']} harga_beli {lama}->{baru}")
        print("Harga beli berhasil diubah.")
        return
    else:
        print("Dibatalkan.")
        return
    lama = b[kolom]
    b[kolom] = baru
    simpan("barang")
    catat_log(admin["username"], f"UBAH BARANG {b['kode']} {kolom} {lama}->{baru}")
    print("Data barang berhasil diubah.")

def barang_punya_riwayat(kode):
    return (any(d["kode"] == kode for d in db["detail"])
            or any(m["kode"] == kode for m in db["masuk"])
            or any(k["kode"] == kode for k in db["keluar"]))

def hapus_barang(admin):
    print("\nHAPUS BARANG")
    tabel_barang(db["barang"], "admin")
    b = pilih_barang("Kode barang yang dihapus")
    if b is None:
        print("Dibatalkan.")
        return
    if barang_punya_riwayat(b["kode"]):
        print(f"Ditolak. {b['kode']} sudah pernah terjual atau dicatat masuk/keluar, "
              "jadi tidak boleh dihapus.")
        return
    if not konfirmasi(f"Apakah ingin hapus barang {b['kode']} - {b['nama']}?"):
        print("Dibatalkan.")
        return
    db["barang"].remove(b)
    db["beli"] = [r for r in db["beli"] if r["kode"] != b["kode"]]
    simpan("barang")
    simpan("beli")
    catat_log(admin["username"], f"HAPUS BARANG {b['kode']}")
    print(f"Barang {b['kode']} dihapus.")

def kelola_barang(admin):
    jalankan_menu("KELOLA DATA BARANG", [
        ("Lihat dan cari barang", lambda: menu_lihat_cari("admin")),
        ("Tambah barang", lambda: tambah_barang(admin)),
        ("Ubah barang", lambda: ubah_barang(admin)),
        ("Hapus barang", lambda: hapus_barang(admin)),
    ])

def barang_masuk(petugas):
    print("\nCATAT BARANG MASUK")
    tabel_barang(db["barang"], "gudang")
    b = pilih_barang("Kode barang")
    if b is None:
        print("Dibatalkan.")
        return
    jumlah = input_angka("Jumlah masuk (atau 'batal'): ", 1, boleh_batal=True)
    if jumlah is None:
        print("Dibatalkan.")
        return
    pemasok = input_teks("Pemasok : ")
    id_masuk = buat_id("MSK", "masuk", "id")
    status_lama = status_stok(b)
    b["stok"] += jumlah
    db["masuk"].append({"id": id_masuk, "tanggal": tanggal_hari_ini(), "kode": b["kode"],
                        "jumlah": jumlah, "pemasok": pemasok, "petugas": petugas["username"]})
    simpan("masuk")
    simpan("barang")
    catat_log(petugas["username"], f"BARANG MASUK {id_masuk} {b['kode']} {jumlah}")
    print(f"Tercatat {id_masuk}. Stok {b['nama']} sekarang {b['stok']} "
          f"(status {status_lama} -> {status_stok(b)}).")

def barang_keluar(petugas):
    print("\nCATAT BARANG KELUAR (selain penjualan)")
    tabel_barang(db["barang"], "gudang")
    b = pilih_barang("Kode barang")
    if b is None:
        print("Dibatalkan.")
        return
    if b["stok"] == 0:
        print("Stok barang ini 0, tidak ada yang bisa dikeluarkan.")
        return
    jumlah = input_jumlah(f"Jumlah keluar (stok {b['stok']}, atau 'batal'): ", b["stok"])
    if jumlah is None:
        print("Dibatalkan.")
        return
    print("Alasan: 1. RUSAK  2. KADALUARSA  3. RETUR  4. LAINNYA")
    alasan = input_pilihan("Pilih alasan (angka atau nama): ", ALASAN_KELUAR, nomor=True)
    keterangan = input_teks("Keterangan (Enter = -): ", default="-")
    id_keluar = buat_id("KLR", "keluar", "id")
    b["stok"] -= jumlah
    db["keluar"].append({"id": id_keluar, "tanggal": tanggal_hari_ini(), "kode": b["kode"],
                         "jumlah": jumlah, "alasan": alasan, "keterangan": keterangan,
                         "petugas": petugas["username"]})
    simpan("keluar")
    simpan("barang")
    catat_log(petugas["username"], f"BARANG KELUAR {id_keluar} {b['kode']} {jumlah} {alasan}")
    print(f"Tercatat {id_keluar}. Stok {b['nama']} sekarang {b['stok']} (status {status_stok(b)}).")

def cetak_peringatan():
    """Barang berstatus MINIMUM atau HABIS, ditandai ⚠️."""
    print("STOK HAMPIR HABIS")
    daftar = [b for b in db["barang"] if status_stok(b) != "AMAN"]
    if not daftar:
        print("Semua stok aman.")
        return
    lebar = max(len(b["nama"]) for b in daftar)
    for b in daftar:
        print(f"⚠️ {b['kode']}  {b['nama']:<{lebar}}  stok {b['stok']:<4} min {b['stok_min']:<4} {status_stok(b)}")

def hitung_status():
    jumlah = {"AMAN": 0, "MINIMUM": 0, "HABIS": 0}
    for b in db["barang"]:
        jumlah[status_stok(b)] += 1
    return jumlah

def daftar_stok():
    print("\nDAFTAR STOK")
    tabel_barang(db["barang"], "gudang")
    j = hitung_status()
    print(f"\nAMAN: {j['AMAN']} | MINIMUM: {j['MINIMUM']} | HABIS: {j['HABIS']}")

def kartu_stok():
    print("\nKARTU STOK")
    tabel_barang(db["barang"], "gudang")
    b = pilih_barang("Kode barang")
    if b is None:
        print("Dibatalkan.")
        return
    tanggal_trx = {t["no"]: t["tanggal"] for t in db["transaksi"]}
    riwayat = []   # (tanggal, urutan, jenis, jumlah, keterangan)
    for m in db["masuk"]:
        if m["kode"] == b["kode"]:
            riwayat.append((m["tanggal"], 0, "MASUK", m["jumlah"], f"{m['id']} dari {m['pemasok']}"))
    for k in db["keluar"]:
        if k["kode"] == b["kode"]:
            riwayat.append((k["tanggal"], 1, "KELUAR", k["jumlah"], f"{k['alasan']} - {k['keterangan']}"))
    for d in db["detail"]:
        if d["kode"] == b["kode"]:
            riwayat.append((tanggal_trx.get(d["no"], "0000-00-00"), 2, "TERJUAL", d["jumlah"], d["no"]))
    riwayat.sort(key=lambda r: (r[0], r[1], r[4]))

    print(f"\n{b['kode']} - {b['nama']}")
    if riwayat:
        baris = [[tampil_tanggal(r[0]), r[2], r[3], r[4]] for r in riwayat]
        cetak(format_tabel(["Tanggal", "Jenis", "Jumlah", "Keterangan"], baris, ["<", "<", ">", "<"]))
    else:
        print("Belum ada riwayat untuk barang ini.")
    print(f"Stok saat ini : {b['stok']} (status {status_stok(b)})")


def hitung_total(keranjang):
    return sum(cari_kode(kode)["harga"] * jml for kode, jml in keranjang.items())


def tampilkan_keranjang(keranjang):
    print("\nKERANJANG")
    if not keranjang:
        print("(kosong)")
        return
    baris = []
    for no, (kode, jml) in enumerate(keranjang.items(), start=1):
        b = cari_kode(kode)
        baris.append([no, kode, b["nama"], rupiah(b["harga"]), jml, rupiah(b["harga"] * jml)])
    cetak(format_tabel(["No", "Kode", "Nama", "Harga", "Jml", "Subtotal"], baris,
                       [">", "<", "<", ">", ">", ">"]))
    print(f"TOTAL : {rupiah(hitung_total(keranjang))}")


def pilih_barang_kasir():
    """Pilih lewat kode ATAU pencarian nama. Enter = batal -> None."""
    while True:
        teks = input("Kode atau nama barang (Enter = batal): ").strip()
        if not teks:
            return None
        b = cari_kode(normalisasi_kode(teks))
        if b:
            return b
        hasil = cari_barang(teks)
        if not hasil:
            print(f"Barang '{teks}' tidak ditemukan.")
        elif len(hasil) == 1:
            return hasil[0]
        else:
            print(f"Ditemukan {len(hasil)} barang. Ketik kode barangnya:")
            tabel_barang(hasil, "kasir")

def tambah_item(keranjang):
    b = pilih_barang_kasir()
    if b is None:
        return
    if b["stok"] == 0:
        print(f"Stok {b['nama']} habis, tidak bisa dijual.")
        return
    sudah = keranjang.get(b["kode"], 0)       # item yang sama digabung
    tersedia = b["stok"] - sudah
    if tersedia == 0:
        print(f"Semua stok {b['nama']} ({b['stok']}) sudah ada di keranjang.")
        return
    jumlah = input_jumlah(f"Jumlah {b['nama']} (tersedia {tersedia}, atau 'batal'): ", tersedia)
    if jumlah is None:
        print("Dibatalkan.")
        return
    keranjang[b["kode"]] = sudah + jumlah
    print(f"{b['nama']} x{jumlah} masuk keranjang.")

def pilih_item_keranjang(keranjang):
    tampilkan_keranjang(keranjang)          # isi keranjang tampil dulu
    daftar = list(keranjang.keys())
    while True:
        no = input_angka("Nomor item (atau 'batal'): ", 1, boleh_batal=True)
        if no is None:
            return None
        if no <= len(daftar):
            return daftar[no - 1]
        print(f"Nomor tidak valid. Pilih 1 sampai {len(daftar)}.")

def ubah_item(keranjang):
    if not keranjang:
        print("Keranjang kosong.")
        return
    kode = pilih_item_keranjang(keranjang)
    if kode is None:
        return
    b = cari_kode(kode)
    jumlah = input_jumlah(f"Jumlah baru {b['nama']} (stok {b['stok']}, atau 'batal'): ", b["stok"])
    if jumlah is None:
        print("Dibatalkan.")
        return
    keranjang[kode] = jumlah
    print(f"Jumlah {b['nama']} diubah menjadi {jumlah}.")

def hapus_item(keranjang):
    if not keranjang:
        print("Keranjang kosong.")
        return
    kode = pilih_item_keranjang(keranjang)
    if kode is None:
        return
    del keranjang[kode]
    print(f"{kode} dihapus dari keranjang.")

def susun_struk(trx, rincian, nama_kasir):
    dobel, garis = "=" * LEBAR, "-" * LEBAR
    baris = [dobel, "SMK MART".center(LEBAR), dobel,
             f"No. Transaksi : {trx['no']}",
             f"Tanggal       : {tampil_tanggal(trx['tanggal'])} {trx['waktu']}",
             f"Kasir         : {nama_kasir}", garis]
    for d in rincian:
        baris.append(d["nama"])
        baris.append(kiri_kanan(f"  {d['jumlah']} x {angka(d['harga'])}", angka(d["subtotal"])))
    baris += [garis,
              kiri_kanan("TOTAL", rupiah(trx["total"])),
              kiri_kanan("BAYAR", rupiah(trx["bayar"])),
              kiri_kanan("KEMBALI", rupiah(trx["kembalian"])),
              dobel, "Terima kasih telah berbelanja!".center(LEBAR)]
    return baris

def selesaikan_transaksi(kasir, keranjang, total, bayar):
    """Dipanggil setelah dikonfirmasi: kurangi stok, simpan data, cetak struk."""
    for kode, jml in keranjang.items():                 # cek ulang sebelum stok dikurangi
        if jml > cari_kode(kode)["stok"]:
            print(f"Stok {cari_kode(kode)['nama']} tidak cukup lagi. Transaksi dibatalkan.")
            return False

    sekarang = datetime.now()
    trx = {"no": buat_id("TRX", "transaksi", "no"), "tanggal": f"{sekarang:%Y-%m-%d}",
           "waktu": f"{sekarang:%H:%M:%S}", "kasir": kasir["username"],
           "total": total, "bayar": bayar, "kembalian": bayar - total}
    rincian = []
    for kode, jml in keranjang.items():
        b = cari_kode(kode)
        b["stok"] -= jml
        rincian.append({"no": trx["no"], "kode": kode, "nama": b["nama"], "harga": b["harga"],
                        "jumlah": jml, "subtotal": b["harga"] * jml})
    db["transaksi"].append(trx)
    db["detail"].extend(rincian)
    simpan("transaksi")
    simpan("detail")
    simpan("barang")

    struk = susun_struk(trx, rincian, kasir["nama"])
    tulis_teks(os.path.join(DIR_STRUK, f"{trx['no']}.txt"), struk)
    print()
    cetak(struk)
    print(f"\nTransaksi {trx['no']} berhasil. Struk disimpan di struk/{trx['no']}.txt")
    catat_log(kasir["username"], f"TRANSAKSI {trx['no']}")

    for kode in keranjang:                               # pesan stok minimum untuk kasir
        b = cari_kode(kode)
        if status_stok(b) != "AMAN":
            print(f"⚠️ Stok {b['nama']} ({kode}) tersisa {b['stok']}, (batas min: {b['stok_min']})")
    return True

def bayar_transaksi(kasir, keranjang):
    """Return True bila transaksi selesai, False bila kembali ke keranjang."""
    total = hitung_total(keranjang)
    print(f"\nTOTAL YANG HARUS DIBAYAR : {rupiah(total)}")
    while True:
        bayar = input_angka("Uang bayar (Enter = uang pas, 'batal' = kembali): ", 1,
                            boleh_batal=True, default=total)
        if bayar is None:
            return False
        if bayar < total:
            print(f"Uang kurang {rupiah(total - bayar)}. Masukkan ulang.")
            continue
        break
    print(f"Kembalian : {rupiah(bayar - total)}")
    if not konfirmasi("Konfirmasi transaksi ini?"):
        print("Belum dikonfirmasi, kembali ke keranjang.")
        return False
    return selesaikan_transaksi(kasir, keranjang, total, bayar)


def transaksi_penjualan(kasir):
    keranjang = {}      # kode -> jumlah (stok baru berkurang setelah konfirmasi)
    print("\nTRANSAKSI PENJUALAN")
    while True:
        tampilkan_keranjang(keranjang)
        print("\n1. Tambah barang  2. Ubah jumlah  3. Hapus item  4. Bayar  0. Batalkan transaksi")
        pilih = input_pilihan("Pilih: ", ("0", "1", "2", "3", "4"))
        if pilih == "1":
            tambah_item(keranjang)
        elif pilih == "2":
            ubah_item(keranjang)
        elif pilih == "3":
            hapus_item(keranjang)
        elif pilih == "4":
            if not keranjang:
                print("Keranjang masih kosong. Minimal satu item.")
            elif bayar_transaksi(kasir, keranjang):
                return
        elif not keranjang or konfirmasi("Batalkan transaksi? Keranjang akan dikosongkan"):
            print("Transaksi dibatalkan.")
            return


def simpan_laporan(baris, awalan, awal, akhir):
    nama_file = f"{awalan}_{awal.replace('-', '')}_{akhir.replace('-', '')}.txt"
    tulis_teks(os.path.join(DIR_LAPORAN, nama_file), baris)
    print(f"Laporan disimpan di laporan/{nama_file}")


def tampilkan_dan_tawarkan_simpan(baris, awalan, awal, akhir):
    print()
    cetak(baris)
    if konfirmasi("\nSimpan laporan ke file .txt?"):
        simpan_laporan(baris, awalan, awal, akhir)

def judul_laporan(nama, awal, akhir):
    return ["=" * LEBAR, nama, "=" * LEBAR,
            f"Periode : {tampil_tanggal(awal)} s.d. {tampil_tanggal(akhir)}",
            f"Dicetak : {datetime.now():%d-%m-%Y %H:%M:%S}", ""]

PERIODE = {"1": "Hari ini", "2": "Minggu ini", "3": "Bulan ini"}


def awal_periode(kode):
    """Tanggal awal (YYYY-MM-DD) untuk hari ini / minggu ini (mulai Senin) / bulan ini."""
    hari = date.today()
    if kode == "2":
        hari -= timedelta(days=hari.weekday())
    elif kode == "3":
        hari = hari.replace(day=1)
    return hari.isoformat()


def untung_kotor(nomor):
    """(harga jual - harga beli) x jumlah. Barang tanpa harga beli tidak dihitung."""
    untung = 0
    for d in db["detail"]:
        beli = harga_beli(d["kode"])
        if d["no"] in nomor and beli > 0:
            untung += (d["harga"] - beli) * d["jumlah"]
    return untung


def susun_laporan_penjualan(awal, akhir):
    """Return list baris laporan, atau None bila tidak ada transaksi."""
    trx = [t for t in db["transaksi"] if awal <= t["tanggal"] <= akhir]
    if not trx:
        return None
    nomor = {t["no"] for t in trx}
    baris = judul_laporan("LAPORAN PENJUALAN SMK MART", awal, akhir)

    baris.append("DAFTAR TRANSAKSI")
    isi = [[t["no"], tampil_tanggal(t["tanggal"]), t["waktu"], t["kasir"],
            rupiah(t["total"]), rupiah(t["bayar"]), rupiah(t["kembalian"])] for t in trx]
    baris += format_tabel(["No", "Tanggal", "Waktu", "Kasir", "Total", "Bayar", "Kembali"], isi,
                          ["<", "<", "<", "<", ">", ">", ">"])
    baris += ["", f"Jumlah transaksi : {len(trx)}",
              f"Total penjualan  : {rupiah(sum(t['total'] for t in trx))}",
              f"Untung kotor     : {rupiah(untung_kotor(nomor))}", ""]

    per_hari = {}
    for t in trx:
        jml, tot = per_hari.get(t["tanggal"], (0, 0))
        per_hari[t["tanggal"]] = (jml + 1, tot + t["total"])
    baris.append("PENJUALAN PER HARI")
    baris += [f"{tampil_tanggal(h)} : {jml} transaksi, {rupiah(tot)}"
              for h, (jml, tot) in sorted(per_hari.items())]

    terjual = {}                                     # kode -> [nama, jumlah, omzet, untung]
    for d in db["detail"]:
        if d["no"] in nomor:
            beli = harga_beli(d["kode"])
            r = terjual.setdefault(d["kode"], [d["nama"], 0, 0, 0])
            r[1] += d["jumlah"]
            r[2] += d["subtotal"]
            r[3] += (d["harga"] - beli) * d["jumlah"] if beli > 0 else 0
    urut = sorted(terjual.items(), key=lambda x: (-x[1][1], x[0]))     # seri: urut kode
    baris += ["", "BARANG TERJUAL"]
    baris += format_tabel(["No", "Kode", "Nama", "Terjual", "Penjualan", "Untung kotor"],
                          [[i, k, v[0], v[1], rupiah(v[2]), rupiah(v[3])]
                           for i, (k, v) in enumerate(urut, start=1)],
                          [">", "<", "<", ">", ">", ">"])
    baris.append("5 terlaris: " + ", ".join(f"{k} ({v[1]})" for k, v in urut[:5]))
    baris.append("Untung kotor hanya dihitung untuk barang yang harga belinya sudah diisi.")

    per_kasir = {}
    for t in trx:
        jml, tot = per_kasir.get(t["kasir"], (0, 0))
        per_kasir[t["kasir"]] = (jml + 1, tot + t["total"])
    baris += ["", "TOTAL PENJUALAN PER KASIR"]
    baris += [f"{k} : {jml} transaksi, {rupiah(tot)}" for k, (jml, tot) in sorted(per_kasir.items())]
    return baris

def ringkasan_periode():
    """Tabel hari ini / minggu ini / bulan ini."""
    hari_ini = tanggal_hari_ini()
    baris = []
    for kode, nama in PERIODE.items():
        trx = [t for t in db["transaksi"] if awal_periode(kode) <= t["tanggal"] <= hari_ini]
        baris.append([nama, len(trx), rupiah(sum(t["total"] for t in trx)),
                      rupiah(untung_kotor({t["no"] for t in trx}))])
    cetak(format_tabel(["Periode", "Transaksi", "Penjualan", "Untung kotor"], baris,
                       ["<", ">", ">", ">"]))
    print("Untung kotor = (harga jual - harga beli) x jumlah terjual.")


def laporan_penjualan():
    print("\nLAPORAN PENJUALAN")
    ringkasan_periode()
    while True:
        print("\nLihat barang terjual: 1. Hari ini  2. Minggu ini  3. Bulan ini  4. Pilih tanggal")
        pilih = input("Pilih (Enter = selesai): ").strip()
        if not pilih:
            return
        if pilih in PERIODE:
            awal, akhir = awal_periode(pilih), tanggal_hari_ini()
        elif pilih == "4":
            awal, akhir = input_rentang_tanggal()
        else:
            print("Pilihan tidak valid.")
            continue
        baris = susun_laporan_penjualan(awal, akhir)
        if baris is None:
            print("Tidak ada data transaksi pada periode ini.")
            continue
        tampilkan_dan_tawarkan_simpan(baris, "laporan_penjualan", awal, akhir)


def susun_laporan_gudang(awal, akhir):
    baris = judul_laporan("LAPORAN STOK DAN AKTIVITAS GUDANG", awal, akhir)


    baris.append("DAFTAR STOK SAAT INI")
    isi = [[b["kode"], b["nama"], b["stok"], b["stok_min"], status_stok(b)] for b in db["barang"]]
    baris += format_tabel(["Kode", "Nama", "Stok", "Min", "Status"], isi, ["<", "<", ">", ">", "<"])

    masuk = [m for m in db["masuk"] if awal <= m["tanggal"] <= akhir]
    baris += ["", "BARANG MASUK"]
    if masuk:
        baris += format_tabel(
            ["ID", "Tanggal", "Kode", "Nama", "Jumlah", "Pemasok", "Petugas"],
            [[m["id"], tampil_tanggal(m["tanggal"]), m["kode"], nama_barang(m["kode"]),
              m["jumlah"], m["pemasok"], m["petugas"]] for m in masuk],
            ["<", "<", "<", "<", ">", "<", "<"])
    else:
        baris.append("(tidak ada data)")

    keluar = [k for k in db["keluar"] if awal <= k["tanggal"] <= akhir]
    baris += ["", "BARANG KELUAR"]
    if keluar:
        baris += format_tabel(
            ["ID", "Tanggal", "Kode", "Nama", "Jumlah", "Alasan", "Keterangan", "Petugas"],
            [[k["id"], tampil_tanggal(k["tanggal"]), k["kode"], nama_barang(k["kode"]),
              k["jumlah"], k["alasan"], k["keterangan"], k["petugas"]] for k in keluar],
            ["<", "<", "<", "<", ">", "<", "<", "<"])
    else:
        baris.append("(tidak ada data)")

    baris += ["", "RINGKASAN",
              f"Barang masuk  : {len(masuk)} catatan, total {sum(m['jumlah'] for m in masuk)} unit",
              f"Barang keluar : {len(keluar)} catatan, total {sum(k['jumlah'] for k in keluar)} unit"]
    return baris

def laporan_gudang():
    print("\nLAPORAN STOK DAN AKTIVITAS GUDANG")
    awal, akhir = input_rentang_tanggal()
    tampilkan_dan_tawarkan_simpan(susun_laporan_gudang(awal, akhir), "laporan_gudang", awal, akhir)

def lihat_log():
    print("\20 AKTIVITAS TERAKHIR")
    with open(path_data(FILE_LOG), "r", encoding="utf-8-sig") as f:
       isi = [b.strip().split(PEMISAH, 3) for b in f if b.strip()]
    isi = [b for b in isi if len(b) == 4][-20:]
    if not isi:
        print("Belum ada aktivitas.")
        return
    cetak(format_tabel(["Tanggal", "Waktu", "User", "Aksi"],
                       [[tampil_tanggal(t), w, u, a] for t, w, u, a in isi]))


def tampilkan_beranda(user):
    dobel, garis = "=" * LEBAR, "-" * LEBAR
    hari_ini = tanggal_hari_ini()
    print(f"\n{dobel}\n{'SMK MART - SISTEM TOKO'.center(LEBAR)}\n{dobel}")
    print(f"Pengguna : {user['nama']} ({user['peran']})")
    print(f"Tanggal  : {tampil_tanggal(hari_ini)}")
    print(garis)
    print("RINGKASAN")
    if user["peran"] == "kasir":
        saya = [t for t in db["transaksi"] if t["tanggal"] == hari_ini and t["kasir"] == user["username"]]
        print(f"Transaksi Anda hari ini : {len(saya)} transaksi, {rupiah(sum(t['total'] for t in saya))}")
    else:
        hari = [t for t in db["transaksi"] if t["tanggal"] == hari_ini]
        j = hitung_status()
        print(f"Jenis barang          : {len(db['barang'])}")
        print(f"Stok minimum / habis  : {j['MINIMUM']} / {j['HABIS']}")
        print(f"Penjualan hari ini    : {len(hari)} transaksi, {rupiah(sum(t['total'] for t in hari))}")
        print(garis)
        cetak_peringatan()
    print(garis)

def menu_utama(user):
    peran = user["peran"]
    if peran == "admin":
        items = [
            ("Kelola Pengguna", lambda: kelola_pengguna(user)),
            ("Kelola Data Barang", lambda: kelola_barang(user)),
            ("Daftar Stok dan Kartu Stok", lambda: jalankan_menu("STOK", [
                ("Daftar stok dan peringatan", daftar_stok),
                ("Kartu stok", kartu_stok)])),
            ("Laporan Penjualan", laporan_penjualan),
            ("Laporan Stok dan Aktivitas Gudang", laporan_gudang),
            ("Log Aktivitas", lihat_log),
            ("Ganti Password", lambda: ganti_password(user)),
        ]
    elif peran == "kasir":
        items = [
            ("Lihat dan Cari Barang", lambda: menu_lihat_cari("kasir")),
            ("Transaksi Penjualan", lambda: transaksi_penjualan(user)),
            ("Ganti Password", lambda: ganti_password(user)),
        ]
    else:   # gudang
        items = [
            ("Lihat dan Cari Barang", lambda: menu_lihat_cari("gudang")),
            ("Barang Masuk", lambda: barang_masuk(user)),
            ("Barang Keluar", lambda: barang_keluar(user)),
            ("Daftar Stok dan Peringatan", daftar_stok),
            ("Kartu Stok", kartu_stok),
            ("Laporan Stok dan Aktivitas Gudang", laporan_gudang),
            ("Ganti Password", lambda: ganti_password(user)),
        ]
    jalankan_menu("MENU", items, "Logout", sebelum=lambda: tampilkan_beranda(user))

def main():
    siapkan_folder_dan_file()
    muat_semua()
    pastikan_ada_pengguna()
    print("=" * LEBAR)
    print("SELAMAT DATANG DI SMK MART".center(LEBAR))
    print("=" * LEBAR)
    while True:
        user = login()
        if user is None:
            break
        catat_log(user["username"], "LOGIN")
        menu_utama(user)
        catat_log(user["username"], "LOGOUT")
        print("Anda sudah logout.")
        if not konfirmasi("Login dengan akun lain?"):
            break
    print("Terima kasih. Sampai jumpa!")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram dihentikan.")
        sys.exit(0)









