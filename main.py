import getpass
import hashlib
import os
import re
import sys
from datetime import date, datetime, timedelta

# ======================================================================
# KONSTANTA
# ======================================================================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DIR_DATA = os.path.join(BASE_DIR, "data")
DIR_STRUK = os.path.join(BASE_DIR, "struk")
DIR_LAPORAN = os.path.join(BASE_DIR, "laporan")

PEMISAH = "|"
KARAKTER_TERLARANG = ("|", "│")      # tanda | biasa dan tanda │ (box drawing)
LEBAR = 42                           # lebar garis menu dan struk
MAKS_LOGIN = 3
PERAN = ("admin", "kasir", "gudang")
ALASAN_KELUAR = ("RUSAK", "KADALUARSA", "RETUR", "LAINNYA")

PAKAI_HASH = True


SKEMA = {
    "pengguna": ["username", "password", "nama", "peran", "status"],
    "barang": ["kode", "nama", "kategori", "harga", "stok", "stok_min"],
    "transaksi": ["no", "tanggal", "waktu", "kasir", "total", "bayar", "kembalian"],
    "detail": ["no", "kode", "nama", "harga", "jumlah", "subtotal"],
    "masuk": ["id", "tanggal", "kode", "jumlah", "pemasok", "petugas"],
    "keluar": ["id", "tanggal", "kode", "jumlah", "alasan", "keterangan", "petugas"],
    "beli": ["kode", "harga_beli"],        # tambahan: untuk hitung keuntungan kotor
    "lapis": ["kode", "sisa", "harga_beli"],   # BARU: batch stok (urutan FIFO)
    "modal": ["no", "kode", "modal"],
}
NAMA_FILE = {
    "pengguna": "pengguna.txt",
    "barang": "barang.txt",
    "transaksi": "transaksi.txt",
    "detail": "detail_transaksi.txt",
    "masuk": "barang_masuk.txt",
    "keluar": "barang_keluar.txt",
    "beli": "harga_beli.txt",
    "lapis": "lapisan_stok.txt",
    "modal": "modal_transaksi.txt", 
}
FILE_LOG = "log_aktivitas.txt"
KOLOM_ANGKA = {"harga", "stok", "stok_min", "total", "bayar", "kembalian",
               "jumlah", "subtotal", "harga_beli", "sisa", "modal"}
db = {tabel: [] for tabel in SKEMA}   # seluruh data di memori


# ======================================================================
# FILE DATA (baca, tulis, buat otomatis)
# ======================================================================
def path_data(nama_file):
    return os.path.join(DIR_DATA, nama_file)


def siapkan_folder_dan_file():
    """Buat folder dan file kosong yang belum ada."""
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
    """Tulis ulang satu file data dari memori (lewat file sementara agar aman)."""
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
    """Tambah satu baris ke log_aktivitas.txt: tanggal|waktu|username|aksi."""
    path = path_data(FILE_LOG)
    if os.path.getsize(path) > 0:           # pastikan baris terakhir diakhiri enter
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


# ======================================================================
# FORMAT TAMPILAN (uang, tanggal, tabel)
# ======================================================================
def angka(n):
    return f"{n:,}".replace(",", ".")


def rupiah(n):
    return "Rp " + angka(n)


def tanggal_hari_ini():
    return datetime.now().strftime("%Y-%m-%d")      # format simpan YYYY-MM-DD


def tampil_tanggal(iso):
    """YYYY-MM-DD -> DD-MM-YYYY."""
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


# ======================================================================
# INPUT AMAN (validasi + ulang sampai benar)
# ======================================================================
def input_teks(pesan, default=None, boleh_batal=False):
    """Teks wajib diisi dan tidak boleh mengandung karakter |.
    boleh_batal: 0 atau Enter -> None. default: Enter -> nilai default."""
    while True:
        teks = input(pesan).strip()
        if boleh_batal and teks in ("", "0"):
            return None
        if not teks and default is not None:
            return default
        if not teks:
            print("Input tidak boleh kosong.")
            continue
        if any(k in teks for k in KARAKTER_TERLARANG):
            print("Input tidak boleh mengandung karakter | .")
            continue
        return teks


def input_angka(pesan, minimum=0, boleh_batal=False, default=None, pintasan=None):
    """Bilangan bulat >= minimum.
    boleh_batal : 0, Enter, atau 'batal' -> None.
    default     : Enter -> nilai default (hanya bila boleh_batal False).
    pintasan    : kata khusus -> nilai, contoh {"pas": total}."""
    while True:
        teks = input(pesan).strip()
        if boleh_batal and teks.lower() in ("", "0", "batal"):
            return None
        if pintasan and teks.lower() in pintasan:
            return pintasan[teks.lower()]
        if not teks and default is not None:
            return default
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
    """Pilih salah satu dari 'valid' (tidak peka huruf besar-kecil).
    nomor=True: boleh juga mengetik nomor urutnya. Enter -> default (bila ada)."""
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


def input_tanggal(pesan, boleh_batal=False):
    """Tanggal DD-MM-YYYY -> dikembalikan sebagai YYYY-MM-DD. 0 = batal."""
    while True:
        teks = input(pesan).strip()
        if boleh_batal and teks in ("", "0", "batal"):
            return None
        if not teks:
            print("Tanggal tidak boleh kosong.")
            continue
        try:
            return datetime.strptime(teks, "%d-%m-%Y").strftime("%Y-%m-%d")
        except ValueError:
            print("Format tanggal salah. Gunakan DD-MM-YYYY, contoh 04-11-2026.")


def input_rentang_tanggal(boleh_batal=True):
    ket = " (0 = batal)" if boleh_batal else ""
    while True:
        awal = input_tanggal(f"Tanggal awal  (DD-MM-YYYY){ket}: ", boleh_batal=boleh_batal)
        if awal is None:
            return None, None
        akhir = input_tanggal(f"Tanggal akhir (DD-MM-YYYY){ket}: ", boleh_batal=boleh_batal)
        if akhir is None:
            return None, None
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


def input_password_aman(pesan):
    """Gunakan getpass di terminal asli, dan fallback ke input biasa jika di IDLE."""
    if "idlelib" in sys.modules:
        return input(pesan)
    return getpass.getpass(pesan)


def input_password_baru(pesan="Password baru (min. 6 karakter): ", ulang=False):
    while True:
        pw = input_password_aman(pesan)
        if len(pw) < 6:
            print("Password minimal 6 karakter.")
            continue
        if ulang and input_password_aman("Ulangi password: ") != pw:
            print("Password tidak sama. Ulangi.")
            continue
        return pw


def input_jumlah(pesan, tersedia):
    """Jumlah > 0 dan tidak melebihi 'tersedia'. 0 atau Enter -> None (batal)."""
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
    nomor = {str(i): fungsi for i, (_, fungsi) in enumerate(items, start=1)}
    while True:
        muat_semua()  # Selalu baca data terbaru dari file saat kembali ke menu
        if sebelum:
            sebelum()

        print(f"\n{judul}")
        for i, (teks, _) in enumerate(items, start=1):
            print(f"{i}. {teks}")
        print(f"0. {teks_kembali}")
        pilih = input("Pilih menu: ").strip()
        if pilih in ("0", ""):
            return
        if pilih in nomor:
            nomor[pilih]()
        else:
            print("Pilihan menu tidak valid.")


# ======================================================================
# PASSWORD & PENGGUNA
# ======================================================================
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
        password = input_password_aman("Password : ")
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
        teks = input(f"{pesan} (0 = batal): ").strip().lower()
        if teks in ("", "0"):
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
        username = input_teks("Username (0 = batal) : ", boleh_batal=True)
        if username is None:
            print("Dibatalkan.")
            return
        username = username.lower()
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
    nama = input_teks(f"Nama lengkap [{target['nama']}] (Enter = tetap): ", default=target["nama"])
    peran = input_pilihan(f"Peran [{target['peran']}] (admin/kasir/gudang, Enter = tetap): ",
                          PERAN, default=target["peran"])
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
    user = cari_pengguna(user["username"])
    if not cocok_password(user["password"], input_password_aman("Password lama : ")):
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


# ======================================================================
# BARANG: bantu, tampil, cari
# ======================================================================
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


def pilih_barang(pesan="Kode barang", ket="batal"):
    """Minta kode barang sampai ketemu. 0 atau Enter -> None."""
    while True:
        teks = input(f"{pesan} (0 atau Enter = {ket}): ").strip()
        if teks in ("", "0"):
            return None
        kode = normalisasi_kode(teks)
        b = cari_kode(kode)
        if b:
            return b
        print(f"Barang dengan kode {kode} tidak ditemukan.")


def cari_barang(kata, daftar=None):
    """Cari berdasarkan kode atau sebagian nama (tidak peka huruf besar-kecil)."""
    kata = kata.strip().lower()
    daftar = db["barang"] if daftar is None else daftar
    return [b for b in daftar if kata in b["kode"].lower() or kata in b["nama"].lower()]


def tabel_barang(daftar, peran):
    """Tabel barang. Admin: ada harga beli. Admin dan gudang: stok minimum, status, tanda ⚠️."""
    if not daftar:
        print("Tidak ada data barang.")
        return
    kepala, rata = ["Kode", "Nama", "Kategori"], ["<", "<", "<"]
    if peran == "admin":
        kepala.append("Harga beli")
        rata.append(">")
    kepala += ["Harga jual", "Stok"]
    rata += [">", ">"]
    if peran != "kasir":
        kepala += ["Min", "Status"]
        rata += [">", "<"]
    baris = []
    for b in daftar:
        sel = [b["kode"], b["nama"], b["kategori"]]
        if peran == "admin":
            beli = harga_beli(b["kode"])
            sel.append(rupiah(beli) if beli is not None else "-")
        sel += [rupiah(b["harga"]), b["stok"]]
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


KRITERIA_URUT = {"1": ("kode", "Kode"), "2": ("nama", "Nama"), "3": ("harga", "Harga jual")}


def urutkan_barang(daftar, kriteria, turun):
    return sorted(daftar, key=lambda b: b[kriteria].lower() if kriteria == "nama" else b[kriteria],
                  reverse=turun)


def pilih_kategori():
    """Daftar kategori bernomor. Return nama kategori, atau None bila batal."""
    jumlah = {}
    for b in db["barang"]:
        jumlah[b["kategori"]] = jumlah.get(b["kategori"], 0) + 1
    daftar = sorted(jumlah)
    print("\nKATEGORI BARANG")
    cetak(format_tabel(["No", "Kategori", "Jumlah barang"],
                       [[i, k, jumlah[k]] for i, k in enumerate(daftar, start=1)],
                       [">", "<", ">"]))
    while True:
        no = input_angka("Pilih nomor kategori (0 = batal): ", 1, boleh_batal=True)
        if no is None:
            return None
        if no <= len(daftar):
            return daftar[no - 1]
        print(f"Nomor tidak valid. Pilih 1 sampai {len(daftar)}.")


def lihat_barang(peran):
    """Daftar barang langsung tampil, lalu pilihan: urutkan, kategori, atau cari."""
    if not db["barang"]:
        print("Belum ada barang.")
        return
    kriteria, turun, kategori, kata = "kode", False, None, None
    while True:
        daftar = db["barang"]
        info = []
        if kategori:
            daftar = [b for b in daftar if b["kategori"] == kategori]
            info.append(f"kategori {kategori}")
        if kata:
            daftar = cari_barang(kata, daftar)
            info.append(f"cari '{kata}'")
        nama = next(n for k, n in KRITERIA_URUT.values() if k == kriteria)
        judul = f"urut {nama} {'Descending' if turun else 'Ascending'}"
        print(f"\nDAFTAR BARANG ({' | '.join([judul] + info)})")
        if daftar:
            tabel_barang(urutkan_barang(daftar, kriteria, turun), peran)
            print(f"Menampilkan {len(daftar)} dari {len(db['barang'])} barang.")
        else:
            print("Tidak ada barang yang cocok (filter dihapus otomatis).")
            kategori = kata = None          # supaya tidak "terjebak" di hasil kosong
        print("-" * LEBAR)
        print("Urutkan : (1 = Kode, 2 = Nama, 3 = Harga jual)")
        print("          A = Ascending (naik)   D = Descending (turun) ketik 1A, 2D, 3A ...")

        print("Kategori: ketik K")
        print("Cari    : ketik nama atau kode barang")
        print("Semua   : ketik S (hapus kategori dan pencarian)")
        print("Kembali : ketik 0 atau Enter")
        s = input("Pilihan: ").strip()
        if s in ("", "0"):
            return
        besar = s.upper()
        if besar[:1] in KRITERIA_URUT and besar[1:] in ("", "A", "D"):
            kriteria, turun = KRITERIA_URUT[besar[:1]][0], besar[1:] == "D"

        elif besar == "K":
            pilihan = pilih_kategori()
            if pilihan:
                kategori, kata = pilihan, None
        elif besar == "S":
            kategori = kata = None
        elif re.fullmatch(r"\d[A-Z]?", besar):         # mirip format urut tapi salah, misal 1D
            print("Format urutan salah. Contoh: 1A, 2D, 3A (huruf harus A atau D).")
        elif any(k in s for k in KARAKTER_TERLARANG):
            print("Kata kunci tidak boleh mengandung karakter | .")
        else:
            kata, kategori = s, None


# ======================================================================
# ADMIN: kelola data barang (stok TIDAK diubah di sini)
# ======================================================================
def harga_beli(kode):
    """Harga beli dari harga_beli.txt (None = belum pernah diisi)."""
    for r in db["beli"]:
        if r["kode"] == kode:
            return r["harga_beli"]
    return None



def atur_harga_beli(kode, nilai):
    for r in db["beli"]:
        if r["kode"] == kode:
            r["harga_beli"] = nilai
            break
    else:
        db["beli"].append({"kode": kode, "harga_beli": nilai})
    simpan("beli")


def sinkron_lapis(b):
    """Stok lama (sebelum ada fitur batch) dijadikan satu batch dengan harga beli terakhir."""
    tercatat = sum(l["sisa"] for l in db["lapis"] if l["kode"] == b["kode"])
    selisih = b["stok"] - tercatat
    if selisih > 0:
        beli = harga_beli(b["kode"])
        db["lapis"].insert(0, {"kode": b["kode"], "sisa": selisih,
                               "harga_beli": beli if beli is not None else 0})

def pakai_lapis(b, jumlah):
    """Ambil stok dari batch terlama dulu (FIFO). Return total modal. Panggil SEBELUM stok dikurangi."""
    sinkron_lapis(b)
    modal, perlu = 0, jumlah
    for l in list(db["lapis"]):
        if perlu == 0:
            break
        if l["kode"] != b["kode"]:
            continue
        ambil = min(l["sisa"], perlu)
        modal += ambil * l["harga_beli"]
        l["sisa"] -= ambil
        perlu -= ambil
        if l["sisa"] == 0:
            db["lapis"].remove(l)
    simpan("lapis")
    return modal


def tanya_harga_jual(b, petugas):
    """Tanya harga jual baru. Berlaku untuk SEMUA stok (lama dan baru)."""
    print(f"Harga jual sekarang : {rupiah(b['harga'])}")
    baru = input_angka(f"Harga jual baru (Enter = tetap {angka(b['harga'])}): ", 1,
                       default=b["harga"])
    if baru != b["harga"]:
        lama, b["harga"] = b["harga"], baru
        simpan("barang")
        catat_log(petugas["username"], f"UBAH HARGA JUAL {b['kode']} {lama}->{baru}")
        print(f"Harga jual diubah {rupiah(lama)} -> {rupiah(baru)} (berlaku untuk semua stok).")

def input_kategori_barang():
    """Pilih kategori yang sudah ada lewat nomor (1, 2, 3...) atau ketik nama kategori baru."""
    daftar = sorted({b["kategori"] for b in db["barang"] if b["kategori"]})
    if daftar:
        print("\nPilih Kategori (ketik nomor atau ketik kategori baru):")
        for i, kat in enumerate(daftar, start=1):
            print(f"  {i}. {kat}")
    while True:
        teks = input_teks("Kategori            : ")
        if teks.isdigit():
            idx = int(teks)
            if 1 <= idx <= len(daftar):
                return daftar[idx - 1]
            print(f"Nomor kategori tidak ada (1-{len(daftar)}). Ketik nomor yang valid atau nama kategori baru.")
            continue
        return teks


def tambah_barang(admin):
    muat_semua()
    print("\nTAMBAH BARANG")
    kode = buat_id("BRG", "barang", "kode")
    print(f"Kode barang otomatis : {kode}")
    while True:
        nama = input_teks("Nama barang (0 = batal) : ", boleh_batal=True)
        if nama is None:
            print("Dibatalkan.")
            return
        duplikat = [b for b in db["barang"] if b["nama"].lower() == nama.lower()]
        if duplikat:
            print(f"Peringatan: Barang '{duplikat[0]['nama']}' sudah ada ({duplikat[0]['kode']}).")
            if not konfirmasi("Tetap tambahkan dengan nama ini?", default=False):
                continue
        break
    kategori = input_kategori_barang()
    harga = input_angka("Harga jual (Rp)      : ", 1)
    beli = input_angka("Harga beli (Enter = lewati): ", 0, default=-1)
    stok_min = input_angka("Stok minimum (Enter = 5): ", 0, default=5)
    db["barang"].append({"kode": kode, "nama": nama, "kategori": kategori,
                         "harga": harga, "stok": 0, "stok_min": stok_min})
    simpan("barang")
    if beli >= 0:
        atur_harga_beli(kode, beli)
    catat_log(admin["username"], f"TAMBAH BARANG {kode}")
    print(f"Barang {kode} ditambahkan. Stok awal 0 (isi lewat Barang Masuk di menu gudang).")


def ubah_barang(admin):
    muat_semua()
    print("\nUBAH BARANG")
    tabel_barang(db["barang"], "admin")
    b = pilih_barang("Kode barang yang diubah")
    if b is None:
        print("Dibatalkan.")
        return
    print("\nUbah: ")
    print("1. Nama")
    print("2. Kategori")
    print("3. Harga jual")
    print("4. Stok minimum")
    print("5. Harga beli")
    print("0. Batal")
    pilih = input_pilihan("Pilih (0 atau Enter = batal): ", ("0", "1", "2", "3", "4", "5"), default="0")
    if pilih == "1":
        kolom, baru = "nama", input_teks("Nama baru       : ")
    elif pilih == "2":
        kolom, baru = "kategori", input_kategori_barang()
    elif pilih == "3":
        kolom, baru = "harga", input_angka("Harga jual baru (Rp) : ", 1)
    elif pilih == "4":
        kolom, baru = "stok_min", input_angka("Stok minimum baru: ", 0)
    elif pilih == "5":
        lama = harga_beli(b["kode"])
        baru = input_angka("Harga beli baru (Rp) : ", 0)
        atur_harga_beli(b["kode"], baru)
        lapis_barang = [l for l in db["lapis"] if l["kode"] == b["kode"]]
        if lapis_barang and konfirmasi("Perbarui juga harga modal untuk sisa stok saat ini?"):
            for l in lapis_barang:
                l["harga_beli"] = baru
            simpan("lapis")
        catat_log(admin["username"], f"UBAH BARANG {b['kode']} harga_beli {lama}->{baru}")
        print("Harga beli berhasil diubah.")
        tanya_harga_jual(b, admin)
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
    muat_semua()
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
    db["lapis"] = [r for r in db["lapis"] if r["kode"] != b["kode"]]
    simpan("lapis")
    simpan("barang")
    simpan("beli")
    catat_log(admin["username"], f"HAPUS BARANG {b['kode']}")
    print(f"Barang {b['kode']} dihapus.")


def kelola_barang(admin):
    jalankan_menu("KELOLA DATA BARANG", [
        ("Lihat dan cari barang", lambda: lihat_barang("admin")),
        ("Tambah barang", lambda: tambah_barang(admin)),
        ("Ubah barang", lambda: ubah_barang(admin)),
        ("Hapus barang", lambda: hapus_barang(admin)),
    ])


# ======================================================================
# GUDANG: barang masuk, keluar, stok, peringatan, kartu stok
# ======================================================================
def barang_masuk(petugas):
    """Catat barang masuk satu per satu, otomatis lanjut ke barang berikutnya."""
    muat_semua()
    print("\nCATAT BARANG MASUK")
    pemasok, dicatat = None, 0
    while True:
        print()
        tabel_barang(db["barang"], "gudang")
        b = pilih_barang("Kode barang yang masuk", ket="selesai")
        if b is None:
            break
        jumlah = input_angka(f"Jumlah {b['nama']} yang masuk (0 = batal): ", 1, boleh_batal=True)
        if jumlah is None:
            print("Barang ini dilewati.")
            continue
        if pemasok:
            pemasok = input_teks(f"Pemasok [{pemasok}] (Enter = sama): ", default=pemasok)
        else:
            pemasok = input_teks("Pemasok : ")
        lama_beli = harga_beli(b["kode"])
        if lama_beli is not None:
           beli = input_angka(f"Harga beli per unit (Enter = tetap {angka(lama_beli)}): ",
                              0, default=lama_beli)
        else:
            beli = input_angka("Harga beli per unit: ", 0)

        
        id_masuk = buat_id("MSK", "masuk", "id")
        status_lama = status_stok(b)

        sinkron_lapis(b)
        if beli != lama_beli:
            ket_lama = rupiah(lama_beli) if lama_beli is not None else "belum diisi"
            print(f"Harga beli berubah: {ket_lama} -> {rupiah(beli)}")
            atur_harga_beli(b["kode"], beli)
            tanya_harga_jual(b, petugas)

        b["stok"] += jumlah
        db["lapis"].append({"kode": b["kode"], "sisa": jumlah, "harga_beli": beli})
        simpan("lapis")
        db["masuk"].append({"id": id_masuk, "tanggal": tanggal_hari_ini(), "kode": b["kode"],
                            "jumlah": jumlah, "pemasok": pemasok, "petugas": petugas["username"]})
        simpan("masuk")
        simpan("barang")
        catat_log(petugas["username"], f"BARANG MASUK {id_masuk} {b['kode']} {jumlah} beli {beli}")
        dicatat += 1
        print(f"Tercatat {id_masuk}: {b['nama']} stok sekarang {b['stok']} "
              f"(status {status_lama} -> {status_stok(b)}).")
    print(f"Selesai. {dicatat} barang masuk dicatat.")


def barang_keluar(petugas):
    """Catat barang keluar (selain penjualan), otomatis lanjut ke barang berikutnya."""
    muat_semua()
    print("\nCATAT BARANG KELUAR (selain penjualan)")
    dicatat = 0
    while True:
        print()
        tabel_barang(db["barang"], "gudang")
        b = pilih_barang("Kode barang yang keluar", ket="selesai")
        if b is None:
            break
        if b["stok"] == 0:
            print(f"Stok {b['nama']} 0, tidak ada yang bisa dikeluarkan.")
            continue
        jumlah = input_jumlah(f"Jumlah {b['nama']} yang keluar (stok {b['stok']}, 0 = batal): ", b["stok"])
        if jumlah is None:
            print("Barang ini dilewati.")
            continue
        print("Alasan: 1. RUSAK  2. KADALUARSA  3. RETUR  4. LAINNYA")
        alasan = input_pilihan("Pilih alasan (angka atau nama): ", ALASAN_KELUAR, nomor=True)
        keterangan = input_teks("Keterangan (Enter = -): ", default="-")
        id_keluar = buat_id("KLR", "keluar", "id")
        pakai_lapis(b, jumlah)
        b["stok"] -= jumlah
        db["keluar"].append({"id": id_keluar, "tanggal": tanggal_hari_ini(), "kode": b["kode"],
                             "jumlah": jumlah, "alasan": alasan, "keterangan": keterangan,
                             "petugas": petugas["username"]})
        simpan("keluar")
        simpan("barang")
        catat_log(petugas["username"], f"BARANG KELUAR {id_keluar} {b['kode']} {jumlah} {alasan}")
        dicatat += 1
        print(f"Tercatat {id_keluar}: {b['nama']} stok sekarang {b['stok']} (status {status_stok(b)}).")
    print(f"Selesai. {dicatat} barang keluar dicatat.")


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
    trx_info = {t["no"]: (t["tanggal"], t["waktu"]) for t in db["transaksi"]}
    riwayat = []   # (tanggal, waktu_atau_id, jenis, jumlah, keterangan)
    for m in db["masuk"]:
        if m["kode"] == b["kode"]:
            riwayat.append((m["tanggal"], m["id"], "MASUK", m["jumlah"], f"{m['id']} dari {m['pemasok']}"))
    for k in db["keluar"]:
        if k["kode"] == b["kode"]:
            riwayat.append((k["tanggal"], k["id"], "KELUAR", k["jumlah"], f"{k['alasan']} - {k['keterangan']}"))
    for d in db["detail"]:
        if d["kode"] == b["kode"]:
            tgl, wkt = trx_info.get(d["no"], ("0000-00-00", "00:00:00"))
            riwayat.append((tgl, wkt, "TERJUAL", d["jumlah"], f"{d['no']} ({wkt})"))
    riwayat.sort(key=lambda r: (r[0], r[1], r[4]))

    print(f"\n{b['kode']} - {b['nama']}")
    if riwayat:
        baris = [[tampil_tanggal(r[0]), r[2], r[3], r[4]] for r in riwayat]
        cetak(format_tabel(["Tanggal", "Jenis", "Jumlah", "Keterangan"], baris, ["<", "<", ">", "<"]))
    else:
        print("Belum ada riwayat untuk barang ini.")
    print(f"Stok saat ini : {b['stok']} (status {status_stok(b)})")


# ======================================================================
# KASIR: keranjang, pembayaran, struk
# ======================================================================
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
    """Pilih lewat kode ATAU pencarian nama. 0 atau Enter -> None."""
    while True:
        teks = input("Ketik kode atau nama barang (0 atau Enter = selesai): ").strip()
        if teks in ("", "0"):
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
    """Tambah barang satu per satu. Daftar barang selalu tampil (stok = yang masih tersedia)."""
    print("\nTAMBAH BARANG KE KERANJANG")
    while True:
        print()
        tabel_barang([{**b, "stok": b["stok"] - keranjang.get(b["kode"], 0)}
                      for b in db["barang"]], "kasir")
        print()
        b = pilih_barang_kasir()
        if b is None:
            return
        sudah = keranjang.get(b["kode"], 0)       # item yang sama digabung
        tersedia = b["stok"] - sudah
        if b["stok"] == 0:
            print(f"Stok {b['nama']} habis, tidak bisa dijual.")
            continue
        if tersedia == 0:
            print(f"Semua stok {b['nama']} ({b['stok']}) sudah ada di keranjang.")
            continue
        jumlah = input_jumlah(f"Jumlah {b['nama']} (tersedia {tersedia}, 0 = batal): ", tersedia)
        if jumlah is None:
            print("Dibatalkan.")
            continue
        keranjang[b["kode"]] = sudah + jumlah
        print(f"+ {b['nama']} x{jumlah} masuk keranjang. "
              f"Total sementara: {rupiah(hitung_total(keranjang))}")


def pilih_item_keranjang(keranjang):
    tampilkan_keranjang(keranjang)          # isi keranjang tampil dulu
    daftar = list(keranjang.keys())
    while True:
        no = input_angka("Nomor item (0 = batal): ", 1, boleh_batal=True)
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
    jumlah = input_jumlah(f"Jumlah baru {b['nama']} (stok {b['stok']}, 0 = batal): ", b["stok"])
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
    muat_semua()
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
        modal = pakai_lapis(b, jml)            # BARU: sebelum stok dikurangi
        b["stok"] -= jml
        rincian.append({"no": trx["no"], "kode": kode, "nama": b["nama"], "harga": b["harga"],
                        "jumlah": jml, "subtotal": b["harga"] * jml})
        db["modal"].append({"no": trx["no"], "kode": kode, "modal": modal})   # BARU
    db["transaksi"].append(trx)
    db["detail"].extend(rincian)
    simpan("transaksi")
    simpan("detail")
    simpan("modal")                            # BARU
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
            print(f"⚠️ Stok {b['nama']} ({kode}) tersisa {b['stok']} (batas min: {b['stok_min']})")
    return True


def bayar_transaksi(kasir, keranjang):
    """Return True bila transaksi selesai, False bila kembali ke keranjang."""
    total = hitung_total(keranjang)
    print(f"\nTOTAL YANG HARUS DIBAYAR : {rupiah(total)}")
    while True:
        bayar = input_angka("Uang bayar (Rp), ketik 'pas' = uang pas, 0 = batal: ", 1,
                            boleh_batal=True, pintasan={"pas": total})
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
        print("\n1. Tambah barang")
        print("2. Ubah jumlah")
        print("3. Hapus item")
        print("4. Bayar")
        print("0. Batalkan transaksi")
        pilih = input_pilihan("Pilih: ", ("0", "1", "2", "3", "4"), default="0")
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
        elif not keranjang or konfirmasi("Batalkan transaksi? Keranjang akan dikosongkan", default=False):
            print("Transaksi dibatalkan.")
            return


# ======================================================================
# LAPORAN
# ======================================================================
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


def modal_baris(d):
    """Modal asli saat terjual. Return None jika harga beli belum pernah diatur."""
    for m in db["modal"]:
        if m["no"] == d["no"] and m["kode"] == d["kode"]:
            return m["modal"]
    beli = harga_beli(d["kode"])
    return beli * d["jumlah"] if beli is not None else None


def untung_baris(d):
    modal = modal_baris(d)
    if modal is None:
        return 0
    if modal == 0 and harga_beli(d["kode"]) is None:
        return 0
    return d["subtotal"] - modal



def untung_kotor(nomor):
    return sum(untung_baris(d) for d in db["detail"] if d["no"] in nomor)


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
    terjual = {}   
    for d in db["detail"]:
        if d["no"] in nomor:
            r = terjual.setdefault(d["kode"], [d["nama"], 0, 0, 0])
            r[1] += d["jumlah"]
            r[2] += d["subtotal"]
            r[3] += untung_baris(d)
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
        print("\nLihat barang terjual")
        print("1. Hari ini")
        print("2. Minggu ini")
        print("3. Bulan ini")
        print("4. Pilih tanggal")
        pilih = input("Pilih (Enter = selesai): ").strip()
        if not pilih:
            return
        if pilih in PERIODE:
            awal, akhir = awal_periode(pilih), tanggal_hari_ini()
        elif pilih == "4":
            awal, akhir = input_rentang_tanggal()
            if awal is None: 
                continue 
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
    if awal is None:
        print("Dibatalkan.")
        return
    tampilkan_dan_tawarkan_simpan(susun_laporan_gudang(awal, akhir), "laporan_gudang", awal, akhir)


# ======================================================================
# LOG AKTIVITAS & BERANDA
# ======================================================================
def lihat_log():
    print("\n20 AKTIVITAS TERAKHIR")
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


# ======================================================================
# MENU PER PERAN
# ======================================================================
def menu_utama(user):
    peran = user["peran"]
    if peran == "admin":
        items = [
            ("Kelola Pengguna", lambda: kelola_pengguna(user)),
            ("Kelola Data Barang", lambda: kelola_barang(user)),
            ("Daftar Stok dan Kartu Stok", lambda: jalankan_menu("STOK", [
                ("Daftar stok", daftar_stok),
                ("Kartu stok", kartu_stok)])),
            ("Laporan Penjualan", laporan_penjualan),
            ("Laporan Stok dan Aktivitas Gudang", laporan_gudang),
            ("Log Aktivitas", lihat_log),
            ("Ganti Password", lambda: ganti_password(user)),
        ]
    elif peran == "kasir":
        items = [
            ("Lihat dan Cari Barang", lambda: lihat_barang("kasir")),
            ("Transaksi Penjualan", lambda: transaksi_penjualan(user)),
            ("Ganti Password", lambda: ganti_password(user)),
        ]
    else:   # gudang
        items = [
            ("Lihat dan Cari Barang", lambda: lihat_barang("gudang")),
            ("Barang Masuk", lambda: barang_masuk(user)),
            ("Barang Keluar", lambda: barang_keluar(user)),
            ("Daftar Stok", daftar_stok),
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
