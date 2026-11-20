data_barang = {}

data_pengguna = {
    "U001": {"username": "admin", "password": "admin123", "status": "admin"},
    "U002": {"username": "kasir", "password": "kasir123", "status": "kasir"},
    "U003": {"username": "gudang", "password": "gudang123", "status": "petugas gudang"}
}

def login():
  username = input("username: ")
  password = input("password: ")
  for kode, user in data_pengguna.items():
    if user["username"] == username and user["password"] == password:
       print(f"\nLogin berhasil! Selamat datang, {user['status']}\n")
       return user["status"]
  print("Login gagal!")
  return None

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


def cari_barang():
  print("\n - CARI BARANG -")
  print("1. Cari pakai kode (linear search)")
  pilih = input("Pilih: ")

  if pilih == "1":
     kode = input("masukkan kode barang yang dicari: ")
     hasil = linear_search_kode(kode)
     if hasil:
         k, b = hasil
         print(f"Kode: {k} | Nama: {b['nama']} | Harga: {b['harga']} | Stok: {b['stok']}")
     else:
         print("Barang tidak ditemukan!")


def tambah_barang():
    kode = input("Masukkan Kode Barang: ")
    nama = input("Masukkan Nama Barang: ")
    harga = int(input("Masukkan Harga: "))
    stok = int(input("Masukkan Stok: "))
    stok_min = int(input("Masukkan Stok Minimum: "))
    data_barang[kode] = {"nama": nama, "harga": harga, "stok": stok, "min": stok_min}
    print("Barang berhasil ditambah!")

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
    for kode, barang in hasil:
        print(f"{kode} - {barang['nama']} - Stok {barang['stok']}")

def jual_barang():
    kode = input("Kode barang yang dibeli: ")
    if kode not in data_barang:
        print("Barang tidak ada!")
        return
    jumlah = int(input("Jumlah beli: "))
    if jumlah > data_barang[kode]['stok']:
        print("Stok tidak cukup!")
        return
    data_barang[kode]['stok'] -= jumlah
    total = jumlah * data_barang[kode]['harga']
    print(f"Total bayar = Rp {total}")

def barang_masuk():
    kode = input("Kode barang masuk: ")
    if kode not in data_barang:
        print("Barang tidak ada!")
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
    data_barang[kode]['stok'] -= jumlah
    print("Stok berkurang!")


status_user = None
while status_user is None:
    status_user = login()


while True:
    print(f"\n=== MENU SMK MART | Login sebagai: {status_user} ===")
    print("1. Tambah Barang (admin/gudang)")
    print("2. Lihat Barang")
    print("3. Lihat Barang Urut A-Z (kasir)")
    print("4. Jual Barang (kasir)")
    print("5. Barang Masuk (gudang)")
    print("6. Barang Keluar (gudang)")
    print("7. Cari barang")
    print("8. Keluar")
    pilih = input("Pilih menu (1-8): ")

    if pilih == "1":
        tambah_barang()
    elif pilih == "2":
        tampil_barang()
    elif pilih == "3":
        tampil_sorting()
    elif pilih == "4":
        jual_barang()
    elif pilih == "5":
        barang_masuk()
    elif pilih == "6":
        barang_keluar()
    elif pilih == "7":
        cari_barang()
    elif pilih == "8":
        print("Sampai jumpa!")
        break
    else:
        print("Pilihan salah!")