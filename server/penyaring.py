"""
penyaring.py — PENYARING DERAU PZEM-004T
----------------------------------------
Satu fungsi murni (tidak membaca file / database), dipakai oleh:
  - server/sumber_data.py  saat data masuk (status di website)
  - analisis/bandingkan_penyaring.py  untuk menghitung ulang data lama

Tiga mode, supaya bisa dibandingkan untuk penelitian:
  "lama" : aturan sampai Desember 2026. Arus < 0,001 A selalu dinolkan.
           Masalahnya: daya standby monitor 1,3–1,4 W ikut terbuang karena
           PZEM melaporkan arus 0,000 A pada daya sekecil itu.
  "baru" : arus < 0,001 A dinolkan HANYA bila daya <= batas_derau_w.
           batas_derau_w diambil dari pengukuran stopkontak kosong
           (lihat analisis/analisis_derau.py).
  "mati" : tidak ada penyaringan, semua angka PZEM dipakai apa adanya.

Aturan faktor daya (dipakai mode "lama" dan "baru"):
  Hasil ukur 29 Nov 2026 tanpa beban: PZEM kadang membaca 0,020–0,031 A,
  4,4–7 W dengan PF 0,90–1,00. Beban sungguhan sekecil itu ber-PF rendah
  (0,09–0,77). Jadi "arus sangat kecil + PF hampir 1" = derau.
"""

ARUS_MIN = 0.001      # A. Di bawah ini PZEM melaporkan 0,000 A
ARUS_NOISE = 0.035    # A. Arus maksimum yang masih mungkin derau
PF_NOISE = 0.90       # PF minimum ciri derau
BATAS_DERAU_W = 0.7   # W. Bawaan; ganti dengan hasil ukur stopkontak kosong

MODE = ("lama", "baru", "mati")


def derau(p, i, pf, mode="baru", batas_derau_w=BATAS_DERAU_W):
    """True bila pembacaan (p W, i A, pf) dianggap derau dan harus dinolkan."""
    if mode == "mati" or i is None:
        return False
    if i <= ARUS_NOISE and pf is not None and pf >= PF_NOISE and i >= ARUS_MIN:
        return True                                   # ciri derau stopkontak kosong
    if i < ARUS_MIN:
        if mode == "lama":
            return True
        return p is None or p <= batas_derau_w        # mode "baru"
    return False
