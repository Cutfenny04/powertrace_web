# POWERTRACE — Website monitoring daya (Kelompok 9, Teknik Komputer USK)

## Menjalankan
```
pip install flask pyserial
python powertrace.py --port COM8     # dengan alat (tutup Serial Monitor Arduino IDE dulu)
python powertrace.py --demo          # tanpa alat, data simulasi
```
Buka http://localhost:8080

## Struktur folder
```
powertrace.py              titik mulai: server di laptop (Arduino lewat USB)
wsgi.py                    titik mulai untuk hosting (PythonAnywhere)
kirim_ke_hosting.py        laptop -> hosting: baca Arduino, kirim ke web online
jalankan_online.bat        klik dua kali untuk menjalankan kirim_ke_hosting.py
server/
  data_perangkat.py        ambang daya tiap jenis perangkat + tarif PLN (data referensi)
  pengaturan.py            baca/simpan config.json (profil perangkat, golongan tarif)
  database.py              simpan & ambil sampel dari powertrace.db (SQLite)
  klasifikasi.py           menentukan MATI / STANDBY / IDLE / AKTIF
  sumber_data.py           baca Arduino lewat USB, atau buat data demo
  api.py                   alamat-alamat website (/api/...)
static/
  index.html               kerangka halaman
  css/style.css            palet warna (emerald, forest, emas, hitam, charcoal, putih) & tata letak
  js/util.js               fungsi bantu, angka bergerak, notifikasi, bunyi
  js/ikon.js               ikon perangkat
  js/grafik.js             grafik daya: zoom, geser, pilih rentang, pita kondisi, penanda
  js/tampilan.js           kartu perangkat, angka live, riwayat kejadian
  js/analisis.js           ringkasan rentang, simulasi biaya, bandingkan perangkat
  js/dialog.js             tambah perangkat, wizard kalibrasi, ubah ambang
  js/presentasi.js         mode presentasi layar penuh
  js/app.js                sambungan tombol, ambil data berkala
  vendor/                  Chart.js 4.4.1, plugin zoom 2.0.1, Hammer.js 2.0.8 (lokal, tanpa internet)
  fonts/                   IBM Plex Sans & Mono (lokal)
config.json, powertrace.db dibuat otomatis saat program jalan
```

## Alur data
Arduino (JSON tiap ±1 detik) → `sumber_data.py` → `klasifikasi.py` → `database.py`
→ `api.py` → browser (`static/js/tampilan.js` + `grafik.js`)

## Hosting (web bisa dibuka dari mana saja, walau laptop mati)
Web dan database ditaruh di hosting. Laptop yang tersambung ke Arduino hanya mengirim data.
- Laptop mati: web TETAP bisa dibuka, riwayat & grafik lama tetap ada, tapi tidak ada data baru
  (status bertuliskan "Alat tidak mengirim data sejak ...").
- Laptop menyala + jalankan_online.bat: data live masuk ke web tiap ±1 detik.

### A. Pasang di PythonAnywhere (gratis, sekali saja)
1. Daftar akun gratis di https://www.pythonanywhere.com. Web kalian nanti beralamat
   `https://namaakun.pythonanywhere.com`.
2. Upload folder ini: tab **Files** -> upload `untuk_hosting.zip` (ada di folder ini) -> buka **Bash console** lalu:
   `unzip untuk_hosting.zip -d ~/powertrace_web`
   (atau `git clone <alamat repo GitHub kalian> ~/powertrace_web` kalau sudah di GitHub).
3. Tab **Web** -> **Add a new web app** -> **Manual configuration** -> pilih Python 3 terbaru.
4. Di bagian **Code**, klik file **WSGI configuration**, hapus semua isinya, ganti dengan:
   ```
   import os, sys
   sys.path.insert(0, "/home/NAMAAKUN/powertrace_web")
   os.chdir("/home/NAMAAKUN/powertrace_web")
   os.environ["POWERTRACE_SANDI"] = "kata-sandi-pengelola"
   os.environ["POWERTRACE_TOKEN"] = "token-panjang-acak"
   from wsgi import application
   ```
   Ganti NAMAAKUN, kata sandi, dan token (token = kunci laptop pengirim, buat yang panjang,
   misalnya 20 huruf/angka acak).
5. Klik **Reload** hijau di tab Web, lalu buka `https://namaakun.pythonanywhere.com`.
6. Akun gratis: web harus diperpanjang sebulan sekali dengan tombol
   **"Run until 1 month from today"** di tab Web.

### B. Kirim data dari laptop
1. `pip install pyserial` (sekali saja). Tutup Arduino IDE.
2. Klik dua kali `jalankan_online.bat`, isi port (COM7), alamat web, dan token yang sama.
3. Biarkan jendelanya terbuka. Kalau internet putus, data ditampung (maks. 10 menit)
   lalu dikirim begitu tersambung lagi.

Tanpa hosting (di laptop sendiri) tetap bisa seperti biasa: `python powertrace.py --port COM7`.
Untuk dibuka dari HP di WiFi yang sama: tambah `--host 0.0.0.0 --sandi katasandi`,
lalu buka `http://<IP-laptop>:8080`.
