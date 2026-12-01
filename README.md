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
