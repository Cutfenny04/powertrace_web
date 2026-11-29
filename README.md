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
powertrace.py              titik mulai: hanya menjalankan server
server/
  data_perangkat.py        ambang daya tiap jenis perangkat + tarif PLN (data referensi)
  pengaturan.py            baca/simpan config.json (profil perangkat, golongan tarif)
  database.py              simpan & ambil sampel dari powertrace.db (SQLite)
  klasifikasi.py           menentukan MATI / STANDBY / IDLE / AKTIF
  sumber_data.py           baca Arduino lewat USB, atau buat data demo
  api.py                   alamat-alamat website (/api/...)
static/
  index.html               kerangka halaman
  css/style.css            warna & tata letak
  js/util.js               fungsi bantu + variabel bersama
  js/ikon.js               ikon perangkat
  js/grafik.js             grafik daya (Chart.js)
  js/tampilan.js           mengisi kartu, angka, tabel
  js/dialog.js             pop-up tambah perangkat, kalibrasi, ubah ambang
  js/app.js                tema, tombol, ambil data berkala
  chart.umd.js             Chart.js 4.4.1 (lokal, tanpa internet)
config.json, powertrace.db dibuat otomatis saat program jalan
```

## Alur data
Arduino (JSON tiap ±1 detik) → `sumber_data.py` → `klasifikasi.py` → `database.py`
→ `api.py` → browser (`static/js/tampilan.js` + `grafik.js`)
