import getpass
import hashlib
import json
import math
import os
import sys
from datetime import datetime, timedelta

data_barang = {}
data_pengguna = {}
sesi = {"role": "", "username": ""}
data_transaksi = []
FORMAT_WAKTU = "%d-%m-%Y %H:%M:%S"

ROLE_MAP = {"1": "admin", "2": "kasir", "3": "petugas gudang"}

def hash_password(password):
    """Mengubah passwordteks biasa menjadi hash SHA-256."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def simpan_barang():
    with open("data_barang.json", "w", encoding="utf-8") as f:
        json.dump(data_barang, f, indent=4)

def simpan_pengguna():
    with open("data_pengguna.json", "w", encoding="utf-8") as f:
        json.dump(data_pengguna, f, indent=4)


def simpan_transaksi():
    with open("data_transaksi.json", "w", encoding="utf-8") as f:
        json.dump(data_transaksi, f, indent=4)


def load_data():
    global data_barang, data_pengguna, data_transaksi
    if os.path.exists("data_barang.json"):
        try:
            with open("data_barang.json", "r", encoding="utf-8") as f:
                data_barang = json.load(f)
        except Exception:
            data_barang = {}

    if os.path.exists("data_pengguna.json"):
        try:
            with open("data_pengguna.json", "r", encoding="utf-8") as f:
                data_pengguna = json.load(f)
        except Exception:
            data_pengguna = {}

    if os.path.exists("data_transaksi.json"):
        try:
            with open("data_transaksi.json", "r", encoding="utf-8") as f:
                data_transaksi = json.load(f)
        except Exception:
            data_transaksi = []

    for b in data_barang.values():
        if "aktif" in b:
            b["terhapus"] = 1 if b.pop("aktif") == 0 else 0
        b.setdefault("terhapus", 0)
        if "harga_jual" not in b:
            b["harga_jual"] = b.pop("harga", 0)
        b.setdefault("harga_beli", 0)
    if data_barang:
        simpan_barang()

    for d in data_pengguna.values():
        if "role" not in d:
            d["role"] = d.pop("status", "kasir")
        if "aktif" in d:
            d["terhapus"] = 1 if d.pop("aktif") == 0 else 0
        d.setdefault("terhapus", 0)
        pw = d.get("password", "")
        if len(pw) != 64:
            d["password"] = hash_password(pw)
        if d["password"] == hash_password("admin123"):
            d["wajib_ganti_pw"] = True

    if not data_pengguna:
        data_pengguna["admin"] = {"password": hash_password("admin123"), "role": "admin", "terhapus": 0, "wajib_ganti_pw": True}
        print("Belum ada user, Akun admin dibuat: username=admin, password=admin123")
    simpan_pengguna()
        
def simpan_struk(username, items, total, metode, uang_bayar, kembalian):
    with open("riwayat_transaksi.txt", "a", encoding="utf-8") as f:
        f.write(f"\n[{waktu_sekarang()}] Kasir: {username}\n")
        for nama, jumlah, harga, sub in items:
            f.write(f"- {nama} x{jumlah} @ {rupiah(harga)} = {rupiah(sub)}\n")
        f.write(f"TOTAL BAYAR = {rupiah(total)}\n")
        f.write(f"METODE      = {metode}\n")
        f.write(f"DIBAYAR     = {rupiah(uang_bayar)}\n")
        f.write(f"KEMBALIAN   = {rupiah(kembalian)}\n")
        f.write("-" * 30 + "\n")

def catat_koreksi(username, kode, keterangan):
    with open("riwayat_koreksi.txt", "a", encoding="utf-8") as f:
        f.write(f"[{waktu_sekarang()}] {username} | {kode} | {keterangan}\n")

def rupiah(n):
    return "Rp " + f"{n:,}".replace(",", ".")

def waktu_sekarang():
    return datetime.now().strftime("%d-%m-%Y %H:%M:%S")

def input_int(pesan, minimum=0, default=None):
    while True:
        teks = input(pesan).strip()
        if teks == "" and default is not None:
            return default
        try:
            nilai = int(teks)
            if nilai < minimum:
                print(f"Nilai minimal {minimum}!")
                continue
            return nilai
        except ValueError:
            print("Harus berupa angka!")

def input_teks(pesan):
    """Input teks yang tidak boleh kosong."""
    while True:
        teks = input(pesan).strip()
        if teks:
            return teks
        print("Tidak boleh kosong!")

def input_password(pesan="Password : "):
    """Password tidak tampil di layar saat diketik."""
    return getpass.getpass(pesan)

def konfirmasi(pesan, default=True):
    """Tanya y/t. Tekan Enter (kosong) = pilihan default (yang huruf besar)."""
    pilihan = "[Y/t]" if default else "[y/T]"  
    while True:
        jawab = input(f"{pesan} {pilihan}: ").strip().lower()
        if jawab == "":
            return default
        if jawab in ("y", "ya"):
            return True
        if jawab in ("t", "tidak"):
            return False
        print("Jawab dengan 'y' atau 't'.")

def label_menu(i):
    return str(i + 1) if i < 9 else chr(ord("A") + i - 9)

def header(judul, posisi):
    garis = "=" * 66
    print(f"\n{garis}\n {judul}\n Posisi : {posisi}\n{garis}")

def jalankan_menu(judul, posisi, items, teks_kembali="Kembali"):
    peta = {label_menu(i): fungsi for i, (_, fungsi) in enumerate(items)}
    while True:
        header(judul, posisi)
        for i, (teks, _) in enumerate(items):
            print(f" {label_menu(i):>2}. {teks}")
        print(f" {'0':>2}. {teks_kembali}")
        pilih = input("Pilih: ").strip().upper()
        if pilih == "0":
            return
        if pilih in peta:
            peta[pilih]()
        else:
            print("Pilihan tidak valid!")

def normalisasi_kode(teks):
    """'b001' / 'B001' / '1' -> 'B001'."""
    teks = teks.strip().upper()
    if teks.isdigit():
        return f"B{int(teks):03d}"
    return teks


def barang_aktif():
    """Barang yang belum dihapus. """
    return {k: v for k, v in data_barang.items() if v.get("terhapus", 0) == 0}

def barang_terhapus_dict():
    return {k: v for k, v in data_barang.items() if v.get("terhapus", 0) == 1}

def ambil_barang(kode):
    """Return data barang kalau ada DAN belum dihapus, selain itu None."""
    b = data_barang.get(kode.upper())
    if b and b.get("terhapus", 0) == 0:
        return b
    return None

def buat_kode_baru():
    """B001, B002, ... (barang yang sudah dihapus tetap dihitung, kode tidak dipakai ulang)."""
    terbesar = 0
    for kode in data_barang:
        if kode.startswith("B") and kode[1:].isdigit():
            terbesar = max(terbesar, int(kode[1:]))
    return f"B{terbesar + 1:03d}"

def cek_peringatan_stok(kode):
    """Menampilkan peringatan langsung jika stok barang menyentuh batas minimum."""
    b = ambil_barang(kode)
    if b and b["stok"] <= b.get("min", 0):
        print(f"⚠️ PERINGATAN STOK: Stok '{b['nama']}' ({kode}) tersisa {b['stok']} (batas min: {b.get('min', 0)})!")


def kunci_urut(kriteria):
    if kriteria == "nama":
        return lambda item: item[1]['nama'].lower()
    if kriteria == "harga":
        return lambda item: item[1]['harga_jual']
    return lambda item: item[0]   # kode

def urutkan(daftar, kriteria="kode", turun=False):
    """Insertion sort. daftar = list of (kode, data_barang)."""
    kunci_fn = kunci_urut(kriteria)
    hasil = list(daftar)
    for i in range(1, len(hasil)):
        kunci = hasil[i]
        j = i - 1
        while j >= 0:
            if turun:
                salah_urut = kunci_fn(hasil[j]) < kunci_fn(kunci)
            else:
                salah_urut = kunci_fn(hasil[j]) > kunci_fn(kunci)
            if not salah_urut:
                break
            hasil[j + 1] = hasil[j]
            j = j - 1
        hasil[j + 1] = kunci
    return hasil

def linear_search(kategori, kata):
    """Cari barang satu per satu. kategori: 'kode' (persis) atau 'nama' (mengandung kata)."""
    kata = kata.strip().lower()
    hasil = []
    for kode, b in data_barang.items():
        if b.get("terhapus", 0) == 1:
            continue
        if kategori == "kode" and kode.lower() == kata:
            hasil.append((kode, b))
        elif kategori == "nama" and kata in b['nama'].lower():
            hasil.append((kode, b))
    return hasil

def cetak_tabel(daftar, role):
    """Tabel barang (daftar = list of (kode, data_barang)). Tab diatur f-string."""
    tampil_beli = role != "kasir"
    w_nama = max([len(b['nama']) for _, b in daftar] + [4])
    kepala = f"  {'kode':<6} | {'nama':<{w_nama}} | "
    if tampil_beli:
        kepala += f"{'harga beli':>12} | "
    kepala += f"{'harga jual':>12} | {'stok':>5}"
    print(kepala)
    print("  " + "-" * (len(kepala) - 3))
    for kode, b in daftar:
        tanda = "⚠️ " if b['stok'] <= b.get('min', 0) else "  "
        baris = f"{tanda}{kode:<6} | {b['nama']:<{w_nama}} | "
        if tampil_beli:
            baris += f"{rupiah(b['harga_beli']):>12} | "
        baris += f"{rupiah(b['harga_jual']):>12} | {b['stok']:>5}"
        print(baris)
    print("\nketerangan:")
    print("⚠️ : Stok hampir habis!")

def tampil_daftar_cepat():
    """Daftar barang (urut kode) yang ditampilkan di atas setiap pertanyaan kode barang."""
    print("\n--- DAFTAR BARANG ---")
    aktif = barang_aktif()
    if not aktif:
        print("(belum ada barang)")
        return
    cetak_tabel(urutkan(list(aktif.items()), "kode"), sesi["role"])
    print()

def input_kode(pesan, harus_ada=True, tampil_daftar=True):
    """
    Minta kode barang. Huruf kecil/besar sama saja, ketik angka saja juga bisa (1 = B001).
    Daftar barang ditampilkan dulu supaya tidak perlu hafal kode.
    Tekan Enter (kosong) atau ketik 'batal' untuk kembali -> return None.
    """
    if harus_ada and tampil_daftar:
        if not barang_aktif():
            print("Belum ada barang.")
            return None
        tampil_daftar_cepat()
    while True:
        kode = normalisasi_kode(input(f"{pesan} (Enter = batal): "))
        if kode in ("", "BATAL"):
            return None
        if harus_ada and not ambil_barang(kode):
            print(f"Barang dengan kode {kode} tidak ditemukan. Coba lagi.")
            continue
        return kode


def saran_harga_jual(beli_baru, beli_lama, jual_lama):
    """
    Harga jual otomatis mengikuti harga beli terbaru.
    Margin lama dipertahankan (dalam persen), lalu dibulatkan ke atas per 100.
    Kalau margin lama tidak diketahui, minimal sama dengan harga beli.
    """
    if beli_lama > 0 and jual_lama >= beli_lama:
        saran = beli_baru * (jual_lama / beli_lama)
        saran = math.ceil(saran / 100) * 100
    else:
        saran = beli_baru
    return max(int(saran), beli_baru)

def input_harga_jual(harga_beli, pesan="Harga jual: ", default_saran=None):
    """Fungsi terpusat (DRY) untuk validasi input harga jual dan peringatan rugi."""
    while True:
        if default_saran is not None:
            jual = input_int(f"{pesan}(Enter = pakai saran {rupiah(default_saran)}): ", default=default_saran)
        else:
            jual = input_int(pesan)

        if jual < harga_beli:
            print(f"PERINGATAN: harga jual ({rupiah(jual)}) lebih rendah dari harga beli ({rupiah(harga_beli)}), toko akan rugi!")
            if not konfirmasi("Tetap pakai harga ini?", default=False):
                continue
        return jual

#FITUR ADMIN
def user_aktif_dict():
    return {u: d for u, d in data_pengguna.items() if d.get("terhapus", 0) == 0}

def daftar_user():
    print("\n--- DAFTARKAN USER BARU ---")
    username = input("Username baru: ").strip()
    if not username:
        print("Username tidak boleh kosong!")
        return
    if username in data_pengguna:
        if data_pengguna[username].get("terhapus", 0) == 1:
            print("Username ini ada di data terhapus. Pulihkan lewat menu 'User Terhapus (Pulihkan)'.")
        else:
            print("Username sudah terdaftar!")
        return
    password = input_password("Password: ")
    if not password:
        print("Password tidak boleh kosong!")
        return
    print("Pilih role: 1. admin, 2. kasir, 3. petugas gudang")
    pilih = input("Pilih (1/2/3): ").strip()
    if pilih not in ROLE_MAP:
        print("Pilihan tidak valid!")
        return
    data_pengguna[username] = {"password": hash_password(password), "role": ROLE_MAP[pilih], "terhapus": 0}
    simpan_pengguna()
    print(f"User '{username}' berhasil didaftarkan sebagai {ROLE_MAP[pilih].upper()}!")

def lihat_user():
    print("\n--- DAFTAR USER ---")
    for u, d in user_aktif_dict().items():
        print(f"{u} - {d['role']}")

def hapus_user(username_login):
    """Soft delete: user dipindahkan ke data terhapus, bisa dipulihkan."""
    print("\n--- HAPUS USER ---")
    aktif = user_aktif_dict()
    for u, d in aktif.items():
        print(f"{u} - {d['role']}")
    print()
    while True:
        target = input("Username yang mau dihapus (atau 'batal'): ").strip()
        if target.lower() == "batal":
            print("Dibatalkan")
            return
        if target not in aktif:
            print("Username tidak ditemukan. Coba lagi.")
            continue
        break
    if target == username_login:
        print("Anda tidak bisa menghapus akun yang sedang dipakai!")
        return
    if aktif[target]["role"] == "admin":
        jumlah_admin = [u for u, d in aktif.items() if d["role"] == "admin"]
        if len(jumlah_admin) <= 1:
            print("Tidak bisa! Ini satu-satunya admin.")
            return
    if not konfirmasi(f"Apakah anda yakin ingin menghapus user '{target}'?"):
        print("Dibatalkan")
        return
    ulang = input(f"Verifikasi: ketik ulang username '{target}' untuk melanjutkan: ").strip()
    if ulang != target:
        print("Verifikasi tidak cocok. Dibatalkan.")
        return
    data_pengguna[target]["terhapus"] = 1
    data_pengguna[target]["waktu_hapus"] = waktu_sekarang()
    simpan_pengguna()
    print(f"User '{target}' dihapus. Datanya dipindahkan ke 'User Terhapus' dan bisa dipulihkan.")

def user_terhapus():
    print("\n--- USER TERHAPUS ---")
    terhapus = {u: d for u, d in data_pengguna.items() if d.get("terhapus", 0) == 1}
    if not terhapus:
        print("Tidak ada user terhapus.")
        return
    for u, d in terhapus.items():
        print(f"{u} - {d['role']} - dihapus: {d.get('waktu_hapus', '-')}")
    print()
    while True:
        target = input("Username yang mau dipulihkan (atau 'batal'): ").strip()
        if target.lower() == "batal":
            print("Dibatalkan")
            return
        if target in terhapus:
            break
        print("Username tidak ada di data terhapus. Coba lagi.")
    if not konfirmasi(f"Pulihkan user '{target}'?"):
        print("Dibatalkan")
        return
    data_pengguna[target]["terhapus"] = 0
    data_pengguna[target].pop("waktu_hapus", None)
    simpan_pengguna()
    print(f"User '{target}' berhasil dipulihkan!")

def reset_password_user():
    print("\n--- RESET PASSWORD USER ---")
    aktif = user_aktif_dict()
    for u, d in aktif.items():
        print(f"{u} - {d['role']}")
    print()
    target = input("Username yang mau di-reset passwordnya (atau 'batal'): ").strip()
    if target.lower() == "batal" or target not in aktif:
        print("Dibatalkan atau username tidak ditemukan.")
        return
    pw_baru = input_password(f"Masukkan password baru untuk '{target}': ")
    if not pw_baru:
        print("Password tidak boleh kosong!")
        return
    data_pengguna[target]["password"] = hash_password(pw_baru)
    simpan_pengguna()
    print(f"Password untuk '{target}' berhasil di-reset!")

def cek_nama_kembar(nama_baru):
    """Mengecek apakah nama barang sudah ada di data aktif untuk mencegah duplikasi."""
    mirip = linear_search("nama", nama_baru)
    if mirip:
        print("\n⚠️ Ditemukan barang dengan nama serupa di database:")
        for k, b in mirip:
            print(f"   - {k}: {b['nama']} (Stok: {b['stok']})")
        return konfirmasi("Tetap lanjutkan menambah barang baru?", default=False)
    return True


def tambah_barang(username):
    kode = buat_kode_baru()
    print(f"Kode Barang: {kode}")
    nama = input_teks("Masukkan Nama Barang: ")
    if not cek_nama_kembar(nama):
        print("Penambahan barang dibatalkan.")
        return
    harga_beli = input_int("Masukkan Harga Beli: ")
    harga_jual = input_harga_jual(harga_beli, "Masukkan Harga Jual: ")
    stok = input_int("Masukkan Stok: ")
    stok_min = input_int("Masukkan Stok Minimum (Enter = 5): ", default=5)
    data_barang[kode] = {"nama": nama, "harga_beli": harga_beli, "harga_jual": harga_jual,
                         "stok": stok, "min": stok_min, "terhapus": 0}
    simpan_barang()
    catat_koreksi(username, kode, f"Barang baru '{nama}' ditambahkan (stok awal: {stok})") # <-- Tambahkan baris ini
    print(f"Barang berhasil ditambah dengan kode {kode}!")

def hapus_barang(username):
    """Soft delete: dipindahkan ke 'Barang Terhapus"""
    kode = input_kode("Kode barang yang mau dihapus")
    if kode is None:
        print("Dibatalkan")
        return
    b = data_barang[kode]
    # verivikasi 2 langkah
    if not konfirmasi(f"Apakah anda yakin ingin menghapus barang {kode} - {b['nama']}?"):
        print("Penghapusan dibatalkan")
        return
    ulang = input(f"Verifikasi: ketik ulang kode barang '{kode}' untuk menghapus: ").strip().upper()
    if ulang != kode:
        print("Verifikasi tidak cocok. Penghapusan dibatalkan.")
        return
    b['terhapus'] = 1
    b['waktu_hapus'] = waktu_sekarang()
    simpan_barang()
    catat_koreksi(username, kode, f"Barang {b['nama']} dihapus")
    print(f"Barang {kode} berhasil dihapus!")

def barang_terhapus(username):
    print("\n--- BARANG TERHAPUS ---")
    terhapus = barang_terhapus_dict()
    if not terhapus:
        print("Tidak ada barang terhapus.")
        return
    for kode, b in terhapus.items():
        print(f"Kode: {kode} | Nama: {b['nama']} | Stok: {b['stok']} | Dihapus: {b.get('waktu_hapus', '-')}")
    print()
    while True:
        kode = input("Kode barang yang mau dipulihkan (atau 'batal'): ").strip().upper()
        if kode == "BATAL":
            print("Dibatalkan")
            return
        if kode in terhapus:
            break
        print("Kode tidak ada di data terhapus. Coba lagi.")
    b = data_barang[kode]
    if not konfirmasi(f"Pulihkan barang {kode} - {b['nama']}?"):
        print("Dibatalkan")
        return
    b['terhapus'] = 0
    b.pop('waktu_hapus', None)
    simpan_barang()
    catat_koreksi(username, kode, f"Barang {b['nama']} dipulihkan")
    print(f"Barang {kode} berhasil dipulihkan!")

def edit_barang(username):
    kode = input_kode("Kode barang yang ingin diedit")
    if kode is None:
        print("Dibatalkan")
        return
    b = data_barang[kode]
    print(f"\nData saat ini -> Nama: {b['nama']} | Harga Beli: {rupiah(b['harga_beli'])} | "
          f"Harga Jual: {rupiah(b['harga_jual'])} | Stok: {b['stok']} | Stok Min: {b['min']}")
    print("Mau edit apa?")
    print("1. Koreksi jumlah stok")
    print("2. Edit nama")
    print("3. Edit harga beli (harga jual juga ikut menyesuaikan)")
    print("4. Edit harga jual saja")
    print("5. Edit stok minimum")
    print("6. Batal")
    pilih = input("pilih (1-6): ").strip()

    if pilih == "1":
        lama = b['stok']
        baru = input_int("Jumlah stok yang benar: ")
        b['stok'] = baru
        catat_koreksi(username, kode, f"Stok {lama} -> {baru}")
        print(f"Stok dikoreksi: {lama} -> {baru}")
        cek_peringatan_stok(kode)
    elif pilih == "2":
        lama = b['nama']
        baru = input_teks("Nama baru: ")
        b['nama'] = baru
        catat_koreksi(username, kode, f"Nama {lama} -> {baru}")
        print("Nama berhasil diubah!")
        
    elif pilih == "3":
        beli_lama = b['harga_beli']
        jual_lama = b['harga_jual']
        beli_baru = input_int("Harga beli baru: ")
        saran = saran_harga_jual(beli_baru, beli_lama, jual_lama)
        print(f"Harga beli: {rupiah(beli_lama)} -> {rupiah(beli_baru)}")
        jual_baru = input_harga_jual(beli_baru, "Harga jual baru ", default_saran=saran)
        b['harga_beli'] = beli_baru
        b['harga_jual'] = jual_baru
        catat_koreksi(username, kode,
                      f"Harga beli {beli_lama} -> {beli_baru}, harga_jual {jual_lama} -> {jual_baru}")
        print(f"Berhasil! Harga beli {rupiah(beli_baru)} | Harga jual {rupiah(jual_baru)}")

    elif pilih == "4":
        lama = b['harga_jual']
        baru = input_harga_jual(b['harga_beli'], "Harga jual baru: ")
        b['harga_jual'] = baru
        catat_koreksi(username, kode, f"Harga jual {lama} -> {baru}")
        print("Harga jual berhasil diubah!")
    elif pilih == "5":
        lama = b['min']
        baru = input_int("Stok minimum baru: ")
        b['min'] = baru
        catat_koreksi(username, kode, f"Stok min {lama} -> {baru}")
        print("Stok minimum berhasil diubah!")
        cek_peringatan_stok(kode)
    else:
        print("Dibatalkan")
        return
    simpan_barang()

KRITERIA_URUT = {"1": "kode", "2": "nama", "3": "harga"}
NAMA_KRITERIA = {"kode": "kode", "nama": "nama", "harga": "harga jual"}

def tampil_barang(role):
    """Daftar barang tampil dulu, lalu ada opsi sorting: 1A, 2z, 3a, dst."""
    aktif = list(barang_aktif().items())
    if not aktif:
        print("\nBelum ada barang")
        return
    kriteria, turun = "kode", False
    while True:
        arah = "Z-A" if turun else "A-Z"
        print(f"\n--- DAFTAR BARANG (urut {NAMA_KRITERIA[kriteria]}, {arah}) ---")
        cetak_tabel(urutkan(aktif, kriteria, turun), role)
        print("\nUrutkan berdasarkan: 1. Kode  2. Nama  3. Harga jual")
        print("                     A. Ascending (A-Z) Z. Descending (Z-A)")
        s = input("Contoh 1A atau 2z (Enter = selesai): ").strip().upper()
        if s == "":
            return
        if s[0] in KRITERIA_URUT and s[1:] in ("", "A", "Z"):
            kriteria = KRITERIA_URUT[s[0]]
            turun = (s[1:] == "Z")
        else:
            print("Format salah. Contoh: 1A, 2Z, 3a")

def cari_barang(role):
    print("\n--- CARI BARANG ---")
    print("Cari berdasarkan: 1. Kode  2. Nama  3. Batal")
    while True:
        pilih = input("Pilih (1/2/3): ").strip()
        if pilih in ("1", "2", "3"):
            break
        print("Pilihan tidak valid!")
    if pilih == "3":
        print("Dibatalkan")
        return

    kategori = "kode" if pilih == "1" else "nama"
    while True:
        kata = input(f"Masukkan {kategori} barang yang dicari (atau 'batal'): ").strip()
        if kata.lower() == "batal":
            print("Dibatalkan")
            return
        if not kata:
            print("Tidak boleh kosong!")
            continue
        hasil = linear_search(kategori, kata)
        if not hasil:
            print("Barang tidak ditemukan. Coba lagi.")
            continue
        break
    print(f"\nDitemukan {len(hasil)} barang:")
    cetak_tabel(hasil, role)

def barang_masuk(username):
    tampil_daftar_cepat()
    while True:
        kode = normalisasi_kode(input("Kode barang masuk (Enter = batal, 'baru' = barang baru): "))
        if kode in ("", "BATAL"):
            print("Dibatalkan")
            return
        if kode == "BARU":
            kode = None
            break
        if not kode:
            print("Kode tidak boleh kosong!")
            continue
        if not ambil_barang(kode):
            print(f"Barang dengan kode {kode} tidak ditemukan. Coba lagi.")
            continue
        break

    if kode is None:
        kode_baru = buat_kode_baru()
        print(f"Kode Barang: {kode_baru}")
        nama = input_teks("Nama Barang Baru: ")
        if not cek_nama_kembar(nama):
            print("Penambahan barang dibatalkan.")
            return
        harga_beli = input_int("Harga Beli: ")
        harga_jual = input_harga_jual(harga_beli, "Harga Jual: ")
        stok_min = input_int("Stok Minimum (Enter = 5): ", default=5)
        jumlah = input_int("Jumlah masuk: ")
        data_barang[kode_baru] = {"nama": nama, "harga_beli": harga_beli, "harga_jual": harga_jual,
                                  "stok": jumlah, "min": stok_min, "terhapus": 0}
        simpan_barang()
        catat_koreksi(username, kode_baru, f"Barang masuk baru '{nama}' sejumlah +{jumlah}")
        print(f"Barang baru berhasil dibuat dengan kode: {kode_baru}!")
        return

    b = data_barang[kode]
    jumlah = input_int("Jumlah masuk : ", minimum=1)
    stok_lama = b['stok']
    b['stok'] += jumlah

    print(f"Harga beli saat ini: {rupiah(b['harga_beli'])} | Harga jual: {rupiah(b['harga_jual'])}")
    if konfirmasi("Apakah harga beli barang ini berubah?", default=False):
        beli_lama = b['harga_beli']
        jual_lama = b['harga_jual']
        beli_baru = input_int("Harga beli baru: ")
        saran = saran_harga_jual(beli_baru, beli_lama, jual_lama)
        jual_baru = input_harga_jual(beli_baru, "Harga jual baru ", default_saran=saran)

        b['harga_beli'] = beli_baru
        b['harga_jual'] = jual_baru
        catat_koreksi(username, kode, f"Barang masuk +{jumlah} (stok {stok_lama}->{b['stok']}), harga beli {beli_lama}->{beli_baru}, harga jual {jual_lama}->{jual_baru}")
    else:
        
        catat_koreksi(username, kode, f"Barang masuk +{jumlah} (stok {stok_lama}->{b['stok']})")

    
    simpan_barang()
    print(f"Stok bertambah! Stok sekarang: {b['stok']}")


def barang_keluar(username):
    kode = input_kode("Kode barang keluar/rusak")
    if kode is None:
        print("Dibatalkan")
        return
    barang = data_barang[kode]
    if barang['stok'] <= 0:
        print("Stok barang ini sudah habis, tidak ada yang bisa dikeluarkan.")
        return
    while True:
        jumlah = input_int(f"Jumlah keluar (stok: {barang['stok']}, 0 = batal): ", minimum=0)
        if jumlah == 0:
            print("Dibatalkan")
            return
        if jumlah > barang['stok']:
            print(f"Proses tidak valid! Jumlah ({jumlah}) melebihi stok ({barang['stok']}). Masukkan jumlah barang yang baru.")
            continue
        break

    alasan = input_teks("Keterangan barang keluar (misal: rusak/kadaluarsa):")
    stok_lama = barang['stok']
    barang['stok'] -= jumlah
    simpan_barang()
    catat_koreksi(username, kode, f"Barang keluar -{jumlah} (stok {stok_lama}->{barang['stok']}) | Alasan: {alasan}")
    print(f"Stok berkurang! Stok sekarang: {barang['stok']}")
    cek_peringatan_stok(kode)

def hitung_total(keranjang):
    return sum(ambil_barang(k)['harga_jual'] * j for k, j in keranjang.items())

def tampil_keranjang(keranjang):
    print("\n--- KERANJANG ---")
    if not keranjang:
        print("(kosong)")
        return
    for i, (kode, jumlah) in enumerate(keranjang.items(), start=1):
        b = ambil_barang(kode)
        print(f"{i}. {kode} | {b['nama']} x{jumlah} @ {rupiah(b['harga_jual'])} = {rupiah(b['harga_jual'] * jumlah)}")
    print(f"TOTAL SEMENTARA: {rupiah(hitung_total(keranjang))}")

def tambah_ke_keranjang(keranjang):
    """Kasir bisa mencari barang lewat kode ATAU potongan nama barang."""
    if not barang_aktif():
        print("Belum ada barang.")
        return

    print("\nKetik KODE barang (contoh: B001 atau 1), potongan NAMA barang untuk mencari,")
    print("atau ketik 'list' untuk melihat semua barang.")
    while True:
        kata = input("Cari/Kode barang (Enter = batal): ").strip()
        if kata == "":
            return
        if kata.lower() == "list":
            tampil_daftar_cepat()
            continue

        # 1. Cek apakah input cocok dengan kode barang langsung
        kode_cek = normalisasi_kode(kata)
        if ambil_barang(kode_cek):
            kode = kode_cek
            break

        # 2. Jika bukan kode, cari berdasarkan potongan nama barang
        hasil = linear_search("nama", kata)
        if not hasil:
            print(f"Barang '{kata}' tidak ditemukan. Coba lagi.")
            continue
        if len(hasil) == 1:
            kode = hasil[0][0]
            break
        else:
            print(f"\nDitemukan {len(hasil)} barang yang cocok:")
            cetak_tabel(hasil, "kasir")
            print("Masukkan kode spesifik dari daftar di atas.")

    barang = data_barang[kode]
    sudah = keranjang.get(kode, 0)
    tersedia = barang['stok'] - sudah
    if tersedia <= 0:
        print("Stok barang ini sudah habis / semua sudah masuk keranjang.")
        return
    while True:
        jumlah = input_int(f"Jumlah {barang['nama']} (tersedia: {tersedia}, Enter = 1, 0 = batal): ", default=1)
        if jumlah == 0:
            print("Dibatalkan.")
            return
        if jumlah > tersedia:
            print(f"Stok tidak cukup! Stok tersedia: {tersedia}. Masukkan jumlah lagi.")
            continue
        break
    keranjang[kode] = sudah + jumlah
    print(f"{barang['nama']} x{jumlah} masuk keranjang.")


def pilih_item_keranjang(keranjang):
    """Pilih item berdasarkan nomor. Return kode atau None kalau batal (0)."""
    tampil_keranjang(keranjang)
    daftar = list(keranjang.keys())
    while True:
        no = input_int("Nomor item (0 = batal): ")
        if no == 0:
            return None
        if 1 <= no <= len(daftar):
            return daftar[no - 1]
        print("Nomor tidak valid!")

def ubah_jumlah_keranjang(keranjang):
    if not keranjang:
        print("Keranjang kosong.")
        return
    kode = pilih_item_keranjang(keranjang)
    if kode is None:
        return
    barang = data_barang[kode]
    while True:
        jumlah = input_int(f"Jumlah baru {barang['nama']} (stok: {barang['stok']}, 0 = hapus dari keranjang): ")
        if jumlah > barang['stok']:
            print(f"Stok tidak cukup! Stok tersedia: {barang['stok']}. Masukkan jumlah lagi.")
            continue
        break
    if jumlah == 0:
        del keranjang[kode]
        print(f"{barang['nama']} dihapus dari keranjang.")
    else:
        keranjang[kode] = jumlah
        print(f"Jumlah {barang['nama']} diubah menjadi {jumlah}.")

def hapus_item_keranjang(keranjang):
    if not keranjang:
        print("Keranjang kosong.")
        return
    kode = pilih_item_keranjang(keranjang)
    if kode is None:
        return
    nama = data_barang[kode]['nama']
    if not konfirmasi(f"Apakah ingin hapus barang {nama}?"):
        print("Dibatalkan")
        return
    del keranjang[kode]
    print(f"{nama} dihapus dari keranjang.")

def proses_pembayaran(username, keranjang):
    """Return True kalau transaksi selesai, False kalau kembali ke keranjang."""
    total = hitung_total(keranjang)
    print(f"\nTOTAL YANG HARUS DIBAYAR: {rupiah(total)}")

    while True:
        print("Metode pembayaran: 1. Tunai  2. QRIS  3. Kembali ke keranjang")
        metode_pilih = input("Pilih (1/2/3, Enter = Tunai): ").strip() or "1"
        if metode_pilih in ("1", "2", "3"):
            break
        print("Pilihan tidak valid!")

    if metode_pilih == "3":
        return False

    if metode_pilih == "1":
        metode = "TUNAI"
        while True:
            uang = input_int("Uang diterima (Enter = uang pas, 0 = kembali ke keranjang): ", default=total)
            if uang == 0:
                return False
            if uang < total:
                print(f"Uang kurang {rupiah(total - uang)}! Masukkan uang lagi, atau ketik 0 untuk kembali ubah keranjang.")
                continue
            break
        kembalian = uang - total
    else:
        metode = "QRIS"
        print(f"Silakan scan QRIS sebesar {rupiah(total)}.")
        if not konfirmasi("Pembayaran QRIS sudah diterima?", default=False):
            print("Pembayaran belum diterima, kembali ke keranjang.")
            return False
        uang = total
        kembalian = 0

    # Cek ulang stok sebelum benar-benar dikurangi
    for kode, jumlah in keranjang.items():
        if jumlah > data_barang[kode]['stok']:
            print(f"Stok {data_barang[kode]['nama']} tidak cukup lagi, kembali ke keranjang.")
            return False

    items = []
    rincian = [] # untuk laporan penjualan dan menyimpan harga beli
    kode_terjual = []  # <-- TAMBAHAN 1: Siapkan list penampung kode
    for kode, jumlah in keranjang.items():
        b = data_barang[kode]
        harga = b['harga_jual']
        items.append((b['nama'], jumlah, harga, harga * jumlah))
        rincian.append({"kode": kode, "nama": b['nama'], "jumlah": jumlah,
                        "harga_beli": b['harga_beli'], "harga_jual": harga})
        b['stok'] -= jumlah
        kode_terjual.append(kode)  # <-- TAMBAHAN 2: Catat kode yang dibeli

    print("\n--- STRUK - SMK MART ---")
    print(f"Tanggal   : {waktu_sekarang()}")
    print(f"Kasir     : {username}")
    print("==============================")
    for nama, jumlah, harga, sub in items:
        print(f"{nama} x{jumlah} @ {rupiah(harga)} = {rupiah(sub)}")
    print("-" * 30)
    print(f"TOTAL BAYAR : {rupiah(total)}")
    print(f"METODE      : {metode}")
    print(f"DIBAYAR     : {rupiah(uang)}")
    print(f"KEMBALIAN   : {rupiah(kembalian)}")
    print("==============================")

    simpan_barang()
    simpan_struk(username, items, total, metode, uang, kembalian)
    catat_transaksi(username, rincian, total, metode)
    print("Transaksi berhasil disimpan!")

    # <-- TAMBAHAN 3 & 4: Cek apakah ada barang yang stoknya langsung menipis
    for kode in kode_terjual:
        cek_peringatan_stok(kode)

    return True


def jual_barang(username):
    keranjang = {}   # kode -> jumlah (stok baru dikurangi saat pembayaran selesai)
    print("\n--- TRANSAKSI KASIR ---")
    while True:
        tampil_keranjang(keranjang)
        print("\n1. Tambah barang")
        print("2. Ubah jumlah barang")
        print("3. Hapus barang dari keranjang")
        print("4. Bayar")
        print("5. Batalkan transaksi")
        pilih = input("Pilih (1-5): ").strip()

        if pilih == "1":
            tambah_ke_keranjang(keranjang)
        elif pilih == "2":
            ubah_jumlah_keranjang(keranjang)
        elif pilih == "3":
            hapus_item_keranjang(keranjang)
        elif pilih == "4":
            if not keranjang:
                print("Keranjang masih kosong!")
                continue
            if proses_pembayaran(username, keranjang):
                if konfirmasi("\nLanjut transaksi pembeli berikutnya?"):
                    keranjang.clear()  # Mengosongkan keranjang untuk pembeli baru
                    print("\n--- TRANSAKSI KASIR BARU ---")
                    continue
                return
        elif pilih == "5":
            if not keranjang or konfirmasi("Yakin batalkan transaksi? Keranjang akan dikosongkan", default=False):
                print("Transaksi dibatalkan.")
                return
        else:
            print("Pilihan tidak valid!")

def catat_transaksi(username, rincian, total, metode):
    """Simpan transaksi (lengkap dengan harga beli) untuk laporan penjualan."""
    data_transaksi.append({"waktu": waktu_sekarang(), "kasir": username, "metode": metode,
                           "total": total, "items": rincian})
    simpan_transaksi()

# ---------- LAPORAN PENJUALAN ADMIN ------------
PERIODE = {"1": "Hari ini", "2": "Minggu ini", "3": "Bulan ini"}

def awal_periode(kode):
    hari = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if kode == "1":
        return hari
    if kode == "2":
        return hari - timedelta(days=hari.weekday())  #minggu dimulai dari senin
    return hari.replace(day=1)

def transaksi_periode(kode):
    awal = awal_periode(kode)
    hasil = []
    for t in data_transaksi:
        try:
            waktu_t = datetime.strptime(t.get("waktu", ""), FORMAT_WAKTU)
            if waktu_t >= awal:
                hasil.append(t)
        except ValueError:
            # Melewati entri transaksi jika format waktu di file JSON rusak
            continue
    return hasil

def hitung_untung(daftar):
    """Keuntungan kotor = (harga jual - harga beli) x jumlah terjual."""
    return sum((i["harga_jual"] - i["harga_beli"]) * i["jumlah"]
               for t in daftar for i in t["items"])
def laporan_penjualan():
    kepala = f"{'periode':<11} | {'transaksi':>9} | {'penjualan':>14} | {'untung kotor':>14}"
    print(f"\n--- LAPORAN PENJUALAN ---\n{kepala}\n{'-' * len(kepala)}")
    for kode, nama in PERIODE.items():
        daftar = transaksi_periode(kode)
        penjualan = sum(t["total"] for t in daftar)
        print(f"{nama:<11} | {len(daftar):>9} | {rupiah(penjualan):>14} | {rupiah(hitung_untung(daftar)):>14}")
    print("Keuntungan kotor = (harga jual - harga beli) x jumlah terjual.")

    while True:
        pilih = input("\nLihat barang terjual: 1. Hari ini 2. Minggu ini 3. Bulan ini (Enter = selesai): ").strip()
        if pilih == "":
            return
        if pilih not in PERIODE:
            print("Pilihan tidak valid!")
            continue
        daftar = transaksi_periode(pilih)
        print(f"\n--- BARANG TERJUAL ({PERIODE[pilih].upper()}) ---")
        if not daftar:
            print("(belum ada penjualan)")
            continue
        rekap = {}
        for t in daftar:
            for i in t["items"]:
                r = rekap.setdefault(i["kode"], {"nama": i["nama"], "jumlah": 0, "omzet": 0, "untung": 0})
                r["jumlah"] += i["jumlah"]
                r["omzet"] += i["jumlah"] * i["harga_jual"]
                r["untung"] += i["jumlah"] * (i["harga_jual"] - i["harga_beli"])
        w_nama = max([len(r["nama"]) for r in rekap.values()] + [4])
        kepala = f"{'kode':<6} | {'nama':<{w_nama}} | {'terjual':>7} | {'penjualan':>13} | {'untung kotor':>13}"
        print(f"{kepala}\n{'-' * len(kepala)}")
        for kode, r in sorted(rekap.items(), key=lambda x: x[1]["jumlah"], reverse=True):
            print(f"{kode:<6} | {r['nama']:<{w_nama}} | {r['jumlah']:>7} | "
                  f"{rupiah(r['omzet']):>13} | {rupiah(r['untung']):>13}")
        print()
        for metode in ("TUNAI", "QRIS"):
            sub_t = [t for t in daftar if t["metode"] == metode]
            print(f"{metode:<6}: {len(sub_t)} transaksi = {rupiah(sum(t['total'] for t in sub_t))}")

#--------- MENU ----------
def keluar_program():
    print("Sampai jumpa!")
    sys.exit(0)

def item_kasir():
    return [
        ("Lihat Barang (bisa diurutkan)", lambda: tampil_barang(sesi["role"])),
        ("Cari Barang", lambda: cari_barang(sesi["role"])),
        ("Jual Barang (Transaksi)", lambda: jual_barang(sesi["username"])),
    ]

def item_gudang():
    return [
        ("Lihat Barang (bisa diurutkan)", lambda: tampil_barang(sesi["role"])),
        ("Tambah Barang", lambda: tambah_barang(sesi["username"])),
        ("Hapus Barang", lambda: hapus_barang(sesi["username"])),
        ("Barang Masuk", lambda: barang_masuk(sesi["username"])),
        ("Barang Keluar", lambda: barang_keluar(sesi["username"])),
        ("Cari Barang", lambda: cari_barang(sesi["role"])),
        ("Edit Barang", lambda: edit_barang(sesi["username"])),
        ("Barang Terhapus (Pulihkan)", lambda: barang_terhapus(sesi["username"])),
    ]
    
def menu_utama(username, role):
    """Menu sesuai role. Admin: menu sendiri + 'folder' Menu Kasir dan Menu Gudang."""
    if role == "admin":
        judul, posisi = "MENU ADMIN", "Admin"
        items = [
            ("Laporan Penjualan", laporan_penjualan),
            ("Daftarkan User Baru", daftar_user),
            ("Lihat Semua User", lihat_user),
            ("Reset Password User", reset_password_user),
            ("Hapus User", lambda: hapus_user(username)),
            ("User Terhapus (Pulihkan)", user_terhapus),
            ("📁 Masuk ke Menu Kasir",
             lambda: jalankan_menu("MENU KASIR", "Admin > Kasir", item_kasir(), "Kembali ke Menu Admin")),
            ("📁 Masuk ke Menu Gudang",
             lambda: jalankan_menu("MENU GUDANG", "Admin > Gudang", item_gudang(), "Kembali ke Menu Admin")),

        ]
    elif role == "kasir":
        judul, posisi, items = "MENU KASIR", "Kasir", item_kasir()
    else:
        judul, posisi, items = "MENU GUDANG", "Petugas Gudang", item_gudang()
    items.append(("Keluar Program", keluar_program))
    jalankan_menu(f"{judul} (login: {username})", posisi, items, "Ganti User (Logout)")
    
def wajib_ganti_password(username):
    """Memaksa akun admin default mengganti password saat login pertama kali."""
    print("\n⚠️ KEAMANAN: Anda masih menggunakan password bawaan (default).")
    print("Silakan buat password baru sebelum melanjutkan.")
    while True:
        pw_baru = input_password("Password baru: ")
        if not pw_baru or pw_baru == "admin123":
            print("Password baru tidak boleh kosong atau sama dengan password default!")
            continue
        pw_konfirm = input_password("Konfirmasi password baru: ")
        if pw_baru != pw_konfirm:
            print("Konfirmasi password tidak cocok! Coba lagi.")
            continue
        data_pengguna[username]["password"] = hash_password(pw_baru)
        data_pengguna[username].pop("wajib_ganti_pw", None)
        simpan_pengguna()
        print("Password berhasil diperbarui!")
        break
    
def main():
    load_data()
    print("Data berhasil dimuat! (jika ada)")

    while True:
        print("\n===== SELAMAT DATANG DI SMK MART =====")
        print("Silakan Login")
        username = input("Username :").strip()
        password = input_password("Password :") 
        user = data_pengguna.get(username)
        if not user or user.get('password') != hash_password(password):
            print("Username atau password salah!")
            continue
        if user.get("terhapus", 0) == 1:
            print("Akun ini sudah dihapus. Hubungi admin untuk memulihkannya.")
            continue
        if user.get("wajib_ganti_pw"):
            wajib_ganti_password(username)

        status_user = user["role"]
        sesi["role"] = status_user
        sesi["username"] = username
        print(f"\nLogin sebagai: {user['role'].upper()} ({username})")
        menu_utama(username, user["role"])
        
        
if __name__ == "__main__":
    main()