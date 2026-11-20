data_barang = {}
data_pengguna = {}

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
    harga = int(input("Masukkan Harga: "))
    stok = int(input("Masukkan Stok: "))
    stok_min = int(input("Masukkan Stok Minimum: "))
    data_barang[kode] = {"nama": nama, "harga": harga, "stok": stok, "min": stok_min}
    print("Barang berhasil ditambah!")

def hapus_barang():
    kode = input("Kode barang yang mau dihapus: ")
    if kode not in data_barang:
        print("Barang tidak ada!")
        return
    del data_barang[kode]
    print(f"Barang {kode} berhasil dihapus!")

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

def jual_barang():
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
    print("\n--- STRUK ---")
    for nama, jumlah, sub in keranjang:
        print(f"{nama} x{jumlah} = Rp {sub}")
    print(f"TOTAL BAYAR = Rp {total_bayar}")

def barang_masuk():
    kode = input("Kode barang masuk: ")
    if kode not in data_barang:
        tanya = input(f"Barang {kode} belum ada. Mau tambah baru? (ya/tidak): ")
        if tanya.lower() == 'ya':
            nama = input("Nama Barang Baru: ")
            harga = int(input("Harga: "))
            stok_min = int(input("Stok Minimum: "))
            jumlah = int(input("Jumlah masuk: "))
            data_barang[kode] = {"nama": nama, "harga": harga, "stok": jumlah, "min": stok_min}
            print("Barang baru berhasil dibuat!")
        else:
            print("Dibatalkan")
        return
    jumlah = int(input("Jumlah masuk: "))
    data_barang[kode]['stok'] += jumlah
    print("Stok bertambah!")

def barang_keluar():
    kode = input("Kode barang keluar/rusak: ")
    if kode not in data_barang:
        print("Barang tidak ada!")
        return
    jumlah = int(input("Jumlah keluar: "))
    if jumlah > data_barang[kode]['stok']:
        print("Stok tidak cukup!")
        return
    data_barang[kode]['stok'] -= jumlah
    print("Stok berkurang!")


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
            elif menu == "4": jual_barang()
            elif menu == "5": barang_masuk()
            elif menu == "6": barang_keluar()
            elif menu == "7": cari_barang()
            elif menu == "8": hapus_barang()
            elif menu == "9":
                print("\n--- DAFTAR USER YANG PERNAH LOGIN ---")
                for u, d in data_pengguna.items():
                    print(f"{u} - {d['status']}")
            elif menu == "10": break # ganti user
            elif menu == "11": exit()

        elif status_user == "kasir":
            print("1. Lihat Barang\n2. Cari Barang\n3. Jual Barang (Transaksi)\n4. Ganti User (Logout)\n5. Keluar Program")
            menu = input("Pilih: ")
            if menu == "1": tampil_barang()
            elif menu == "2": cari_barang()
            elif menu == "3": jual_barang()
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
            elif menu == "7": break
            elif menu == "8": exit()