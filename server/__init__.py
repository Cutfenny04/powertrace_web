"""
Paket server POWERTRACE. Urutan alur data:

  sumber_data.py  ->  klasifikasi.py  ->  database.py
  (Arduino/demo)      (MATI/STANDBY/     (simpan ke SQLite)
                       IDLE/AKTIF)
                            |
                         api.py  ->  browser (static/index.html)

  data_perangkat.py : data referensi ambang & tarif
  pengaturan.py     : baca/simpan config.json (profil perangkat, golongan tarif)
"""
