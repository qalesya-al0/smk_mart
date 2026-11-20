import json
import os
from datetime import datetime

data_barang = {}
data_pengguna = {}

def simpan_barang():
    with open("data_barang.json", "w") as f:
        json.dump(data_barang, f, indent=4)

def simpan_pengguna():
    with open("data_pengguna.json", "w") as f:
        json.dump(data_pengguna, f, indent=4)

def load_data():
    global data_barang, data_pengguna
    if os.path.exists("data_barang.json"):
        try:
            with open("data_barang.json", "r") as f:
                data_barang = json.load(f)
        except:
            data_barang = {}

    if os.path.exists("data_pengguna.json"):
        try:
            with open("data_pengguna.json", "r") as f:
                data_pengguna = json.load(f)
        except:
            data_pengguna = {}

def simpan_struk(username, keranjang, total_bayar):
    with open("riwayat_transaksi.txt", "a") as f:
        f.write(f"\n[{datetime.now()}] Kasir: {username}\n")
        for nama, jumlah, sub in keranjang:
            f.write(f"- {nama} x{jumlah} = Rp {sub}\n")
        f.write(f"TOTAL BAYAR = Rp {total_bayar}\n")
        f.write("-" * 30 + "\n")

def catat_koreksi(username, kode, keterangan):
    with open("riwayat_koreksi.txt", "a") as f:
        f.write(f"[{datetime.now()}] {username} | {kode} | {keterangan}\n")

def input_int(pesan, minimum=0):
    while True:
        try:
            nilai = int(input(pesan))
            if nilai < minimum:
                print(f"Nilai minimal {minimum}!")
                continue
            return nilai
        except ValueError:
            print("Harus berupa angka!")

def insertion_sort():
    list_barang = list(data_barang.items())
    for i in range(1, len(list_barang)):
        kunci = list_barang[i]
        j = i - 1
        while j >= 0 and list_barang[j][1]['nama'] > kunci[1]['nama']:
            list_barang[j + 1] = list_barang[j]
            j = j - 1
        list_barang[j + 1] = kunci
    return list_barang

def linear_search_kode(target_kode):
  if target_kode in data_barang:
    return (target_kode, data_barang[target_kode])
  return None

# === FITUR BARANG (DIPAKAI SEMUA ROLE) ===
def tambah_barang():
    kode = input("Masukkan Kode Barang: ")
    if kode in data_barang:
        print("Kode sudah ada!")
        return
    nama = input("Masukkan Nama Barang: ")
    harga = input_int("Masukkan Harga: ")
    stok = input_int("Masukkan Stok: ")
    stok_min = input_int("Masukkan Stok Minimum: ")
    data_barang[kode] = {"nama": nama, "harga": harga, "stok": stok, "min": stok_min}
    simpan_barang()
    print("Barang berhasil ditambah!")

def hapus_barang():
    kode = input("Kode barang yang mau dihapus: ")
    if kode not in data_barang:
        print("Barang tidak ada!")
        return
    del data_barang[kode]
    simpan_barang()
    print(f"Barang {kode} berhasil dihapus!")

def edit_barang(username):
    kode = input("Kode barang yang ingin diedit: ")
    if kode not in data_barang:
        print("Barang tidak ada!")
        return
    b = data_barang[kode]
    print(f"\nData saat ini -> Nama: {b['nama']} | Harga: {b['harga']} | Stok: {b['stok']} | Stok Min: {b['min']}")
    print("Mau edit apa?")
    print("1. Koreksi jumlah stok")
    print("2. Edit nama")
    print("3. Edit harga")
    print("4. Edit stok minimum")
    print("5. Batal")
    pilih = input("pilih (1-5):")

    if pilih == "1":
        lama = b['stok']
        baru = input_int("Jumlah stok yang benar: ")
        b['stok'] = baru
        catat_koreksi(username, kode, f"Stok {lama} -> {baru}")
        print(f"Stok dikoreksi: {lama} -> {baru}")
    elif pilih == "2":
        lama = b['nama']
        baru = input("Nama baru: ")
        if not baru.strip():
            print("Nama tidak boleh kosong!")
            return
        b['nama'] = baru
        catat_koreksi(username, kode, f"Nama {lama} -> {baru}")
        print("Nama berhasil diubah!")
    elif pilih == "3":
        lama = b['harga']
        baru = input_int("Harga baru: ")
        b['harga'] = baru
        catat_koreksi(username, kode, f"Harga {lama} -> {baru}")
        print("Harga berhasil diubah!")
    elif pilih == "4":
        lama = b['min']
        baru = input_int("Stok minimum baru: ")
        b['min'] = baru
        catat_koreksi(username, kode, f"Stok min {lama} -> {baru}")
        print("Stok minimum berhasil diubah!")
    else:
        print("Dibatalkan")
        return
    simpan_barang()

def tampil_barang():
    print("\n--- DAFTAR BARANG ---")
    if len(data_barang) == 0:
        print("Belum ada barang")
        return
    for kode, barang in data_barang.items():
        print(f"Kode: {kode} | Nama: {barang['nama']} | Harga: {barang['harga']} | Stok: {barang['stok']}")
        if barang['stok'] <= barang['min']:
            print(" -> PERINGATAN: Stok hampir habis!")

def tampil_sorting():
    hasil = insertion_sort()
    print("\n--- HASIL SORTING A-Z ---")
    if not hasil:
        print("Belum ada barang")
        return
    for kode, barang in hasil:
        print(f"{kode} - {barang['nama']} - Stok {barang['stok']}")

def cari_barang():
  kode = input("masukkan kode barang yang dicari: ")
  hasil = linear_search_kode(kode)
  if hasil:
      k, b = hasil
      print(f"Kode: {k} | Nama: {b['nama']} | Harga: {b['harga']} | Stok: {b['stok']}")
  else:
      print("Barang tidak ditemukan!")

def jual_barang(username):
    keranjang = []
    total_bayar = 0
    print("\n--- TRANSAKSI KASIR (Ketik 'selesai' kalau sudah) ---")
    while True:
        kode = input("Kode barang (atau 'selesai'): ")
        if kode.lower() == 'selesai':
            break
        if kode not in data_barang:
            print("Barang tidak ada!")
            continue
        jumlah = int(input(f"Jumlah {data_barang[kode]['nama']}: "))
        if jumlah > data_barang[kode]['stok']:
            print("Stok tidak cukup!")
            continue
        subtotal = jumlah * data_barang[kode]['harga']
        keranjang.append((data_barang[kode]['nama'], jumlah, subtotal))
        data_barang[kode]['stok'] -= jumlah
        total_bayar += subtotal
    if not keranjang:
        print("Tidak ada transaksi")
        return
    print("\n--- STRUK - SMK MART ---")
    print(f"Tanggal  : {datetime.now().strftime('%d-%m-%Y %H:%M:%S')}")
    print(f"Kasir    : {username}")
    print("==============================")
    for nama, jumlah, sub in keranjang:
        print(f"{nama} x{jumlah} = Rp {sub}")
    print ("-" * 30)
    print(f"TOTAL BAYAR = Rp {total_bayar}")
    print("==============================")
    
    simpan_barang()
    simpan_struk(username, keranjang, total_bayar)
    print("Transaksi berhasil disimpan!")

def barang_masuk():
    kode = input("Kode barang masuk: ")
    if kode not in data_barang:
        tanya = input(f"Barang {kode} belum ada. Mau tambah baru? (ya/tidak): ")
        if tanya.lower() == 'ya':
            nama = input("Nama Barang Baru: ")
            harga = input_int("Harga: ", minimum=0)
            stok_min = input_int("Stok Minimum: ")
            jumlah = input_int("Jumlah masuk: ")
            data_barang[kode] = {"nama": nama, "harga": harga, "stok": jumlah, "min": stok_min}
            simpan_barang()
            print("Barang baru berhasil dibuat!")
        else:
            print("Dibatalkan")
        return
    jumlah = input_int("Jumlah masuk: ", minimum=1)
    data_barang[kode]['stok'] += jumlah
    simpan_barang()
    print(f"Stok bertambah! Stok sekarang: {data_barang[kode]['stok']}")
    print("(Salah input? Gunakan menu Edit Barang untuk koreksi)")


def barang_keluar():
    kode = input("Kode barang keluar/rusak: ")
    if kode not in data_barang:
        print("Barang tidak ada!")
        return
    jumlah = input_int("Jumlah keluar: ", minimum=1)
    if jumlah > data_barang[kode]['stok']:
        print("Stok tidak cukup!")
        return
    data_barang[kode]['stok'] -= jumlah
    simpan_barang()
    print(f"Stok berkurang! Stok sekarang: {data_barang[kode]['stok']}")
    print("(Salah input? Gunakan menu Edit Barang untuk koreksi)")

load_data()
print("Data berhasil dimuat! (jika ada)")

while True:
    print("\n===== SELAMAT DATANG DI SMK MART =====")
    print("Silakan masukkan identitas Anda")
    username = input("Username : ")
    password = input("Password : ") 
    print("Pilih status: 1. admin, 2. kasir, 3. petugas gudang")
    pilih = input("Pilih (1/2/3): ")

    if pilih == "1":
        status_user = "admin"
    elif pilih == "2":
        status_user = "kasir"
    elif pilih == "3":
        status_user = "petugas gudang"
    else:
        print("Pilihan tidak valid! Ulangi dari awal")
        continue

    # simpan biar bisa dilihat admin ada berapa kasir
    if username not in data_pengguna:
        data_pengguna[username] = {"password": password, "status": status_user}
        simpan_pengguna()

    print(f"\nLogin sebagai: {status_user.upper()} ({username})")

    # LOOP MENU SESUAI ROLE
    while True:
        print(f"\n=== SMK MART | {status_user.upper()} : {username} ===")

        if status_user == "admin":
            print("1. Tambah Barang\n2. Lihat Barang\n3. Sorting A-Z\n4. Jual Barang\n5. Barang Masuk\n6. Barang Keluar\n7. Cari Barang\n8. Hapus Barang\n9. Lihat Semua User\n10. Ganti User (Logout)\n11. Keluar Program")
            menu = input("Pilih: ")
            if menu == "1": tambah_barang()
            elif menu == "2": tampil_barang()
            elif menu == "3": tampil_sorting()
            elif menu == "4": jual_barang(username)
            elif menu == "5": barang_masuk()
            elif menu == "6": barang_keluar()
            elif menu == "7": cari_barang()
            elif menu == "8": hapus_barang()
            elif menu == "9": edit_barang(username)
            elif menu == "10":
                print("\n--- DAFTAR USER YANG PERNAH LOGIN ---")
                for u, d in data_pengguna.items():
                    print(f"{u} - {d['status']}")
            elif menu == "11": break # ganti user
            elif menu == "12": exit()

        elif status_user == "kasir":
            print("1. Lihat Barang\n2. Cari Barang\n3. Jual Barang (Transaksi)\n4. Ganti User (Logout)\n5. Keluar Program")
            menu = input("Pilih: ")
            if menu == "1": tampil_barang()
            elif menu == "2": cari_barang()
            elif menu == "3": jual_barang(username)
            elif menu == "4": break
            elif menu == "5": exit()

        else: 
            print("1. Lihat Barang\n2. Tambah Barang\n3. Hapus Barang\n4. Barang Masuk\n5. Barang Keluar\n6. Cari Barang\n7. Ganti User (Logout)\n8. Keluar Program")
            menu = input("Pilih: ")
            if menu == "1": tampil_barang()
            elif menu == "2": tambah_barang()
            elif menu == "3": hapus_barang()
            elif menu == "4": barang_masuk()
            elif menu == "5": barang_keluar()
            elif menu == "6": cari_barang()
            elif menu == "7": edit_barang(username)
            elif menu == "8": break
            elif menu == "9": exit()