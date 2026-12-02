"""
wsgi.py - titik masuk untuk HOSTING (mis. PythonAnywhere)
==========================================================
Di hosting tidak ada Arduino. Data dikirim oleh laptop lewat kirim_ke_hosting.py
ke alamat /api/kirim, lalu disimpan dan ditampilkan seperti biasa.

Isi dua kata rahasia di file konfigurasi WSGI hosting SEBELUM baris import:
  POWERTRACE_SANDI  kata sandi pengelola (untuk tombol ubah data di web)
  POWERTRACE_TOKEN  kunci laptop pengirim (samakan dengan isian di kirim_ke_hosting)
Lihat langkah lengkap di README.md bagian "Hosting".
"""
import os

from server.api import app, atur_sandi

atur_sandi(os.environ.get("POWERTRACE_SANDI"))
application = app          # nama yang dicari server WSGI
