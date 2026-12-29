"""
bandingkan_penyaring.py — KETEPATAN DETEKSI STATUS: PENYARING LAMA vs BARU vs TANPA PENYARING
---------------------------------------------------------------------------------------------
Data yang SAMA dihitung ulang tiga kali, masing-masing dengan satu mode penyaring,
memakai aturan klasifikasi yang sama dengan website (median 3 hasil baca + ambang profil).

Kondisi sebenarnya diambil dari:
  --label label.csv     kolom: mulai,selesai,perangkat,status
                        contoh: 2027-01-05 20:20,2027-01-05 20:21,monitor fenny,standby
  --penanda penanda.json --perangkat "monitor fenny"
                        penanda yang diketik di website, isinya cukup nama status:
                        aktif / idle / standby / mati / kosong

Ambang perangkat dibaca dari --config (config.json di laptop, atau simpan
https://<akun>.pythonanywhere.com/api/config sebagai config_hosting.json).

Contoh:
  python analisis/bandingkan_penyaring.py powertrace.csv --config config_hosting.json ^
         --penanda penanda.json --perangkat "monitor fenny" --batas 0.7

Hasil: tabel ketepatan per status di layar, hasil_penyaring.csv, dan
matriks_kebingungan.png (kalau matplotlib ada).
"""
import argparse
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "server"))
from data_uji import baca_data, baca_label  # noqa: E402
from penyaring import derau, MODE  # noqa: E402

STATUS = ["MATI", "STANDBY", "IDLE", "AKTIF"]
FLUK_MIN = 1.0          # sama dengan server/klasifikasi.py


def baca_ambang(path):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    prof = cfg["profil"]
    if isinstance(prof, list):                   # format /api/config (hosting)
        return {p["nama"]: p["ambang"] for p in prof}, cfg.get("jendela_sampel", 3)
    return ({n: {k: p[k] for k in ("mati", "standby", "idle")} for n, p in prof.items()},
            cfg.get("jendela_sampel", 3))


def klasifikasi(powers, a):
    """Salinan aturan server/klasifikasi.py -> classify()."""
    level = statistics.median_low(powers)
    diffs = [abs(y - x) for x, y in zip(powers, powers[1:])]
    fluk = statistics.median(diffs) if diffs else 0.0
    if level < a["mati"]:
        return "MATI"
    if level < a["standby"]:
        return "STANDBY"
    if level < a["idle"] and fluk < max(0.15 * level, FLUK_MIN):
        return "IDLE"
    return "AKTIF"


def hitung_status(rows, ambang, n, mode, batas):
    """Status tiap pembacaan bila memakai mode penyaring tertentu."""
    out, jendela, dev_lalu = [], deque(), None
    for r in rows:
        if r["perangkat"] != dev_lalu:
            jendela.clear()
            dev_lalu = r["perangkat"]
        p = 0.0 if derau(r["p"], r["i"], r["pf"], mode, batas) else (r["p"] or 0.0)
        jendela.append((r["ts"], p))
        while len(jendela) > n:
            jendela.popleft()
        while jendela and r["ts"] - jendela[0][0] > 10:
            jendela.popleft()
        a = ambang.get(r["perangkat"])
        out.append(klasifikasi([x[1] for x in jendela], a) if a else None)
    return out


def main():
    ap = argparse.ArgumentParser(description="Bandingkan mode penyaring derau POWERTRACE")
    ap.add_argument("data", help="powertrace.csv atau powertrace.db")
    ap.add_argument("--config", required=True, help="config.json atau hasil /api/config")
    ap.add_argument("--label", help="label.csv (mulai,selesai,perangkat,status)")
    ap.add_argument("--penanda", help="penanda.json dari /api/penanda")
    ap.add_argument("--perangkat", help="nama perangkat untuk --penanda")
    ap.add_argument("--batas", type=float, default=0.7, help="batas_derau_w untuk mode baru")
    a = ap.parse_args()
    if not a.label and not a.penanda:
        ap.error("isi --label atau --penanda")
    if a.penanda and not a.perangkat:
        ap.error("--penanda perlu --perangkat")

    rows = baca_data(a.data)
    ambang, n = baca_ambang(a.config)
    seg = baca_label(a.label, a.penanda, a.perangkat)
    if not seg:
        sys.exit("Tidak ada segmen kondisi. Cek isi label/penanda.")
    devs = {s[2] for s in seg}
    hilang = [d for d in devs if d not in ambang]
    if hilang:
        sys.exit(f"Ambang perangkat {hilang} tidak ada di {a.config}")
    rows = [r for r in rows if r["perangkat"] in devs]

    def label_untuk(r):
        for t0, t1, dev, st in seg:
            if dev == r["perangkat"] and t0 <= r["ts"] < t1:
                return st
        return None

    benar_ = [label_untuk(r) for r in rows]
    hasil, tabel = {}, []
    for mode in MODE:
        st = hitung_status(rows, ambang, n, mode, a.batas)
        mk = defaultdict(Counter)                  # matriks: sebenarnya -> terdeteksi
        for b, s in zip(benar_, st):
            if b:
                mk[b][s] += 1
        hasil[mode] = mk

    print(f"Batas derau mode baru: {a.batas} W | jendela {n} hasil baca\n")
    print(f"{'Kondisi sebenarnya':<20}{'n':>6}" + "".join(f"{m:>10}" for m in MODE))
    for b in STATUS + ["KOSONG"]:
        tot = sum(hasil["lama"][b].values())
        if not tot:
            continue
        target = "MATI" if b == "KOSONG" else b          # stopkontak kosong harus terbaca MATI
        akur = [100 * hasil[m][b][target] / tot for m in MODE]
        print(f"{b:<20}{tot:>6}" + "".join(f"{x:>9.1f}%" for x in akur))
        tabel.append([b, tot] + [round(x, 1) for x in akur])
    total = {m: sum(sum(c.values()) for c in hasil[m].values()) for m in MODE}
    tepat = {m: sum(hasil[m][b]["MATI" if b == "KOSONG" else b] for b in hasil[m]) for m in MODE}
    print(f"{'SEMUA':<20}{total['lama']:>6}" + "".join(f"{100 * tepat[m] / total[m]:>9.1f}%" for m in MODE))
    tabel.append(["SEMUA", total["lama"]] + [round(100 * tepat[m] / total[m], 1) for m in MODE])

    with open("hasil_penyaring.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kondisi_sebenarnya", "jumlah_pembacaan"] + [f"ketepatan_{m}_persen" for m in MODE])
        w.writerows(tabel)
        w.writerow([])
        w.writerow(["mode", "kondisi_sebenarnya"] + STATUS)
        for m in MODE:
            for b in STATUS + ["KOSONG"]:
                if sum(hasil[m][b].values()):
                    w.writerow([m, b] + [hasil[m][b][s] for s in STATUS])
    print("\nTersimpan: hasil_penyaring.csv")

    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        baris = [b for b in STATUS + ["KOSONG"] if sum(hasil["lama"][b].values())]
        fig, axs = plt.subplots(1, 3, figsize=(12, 3.8), sharey=True)
        judul = {"lama": "Penyaring lama", "baru": f"Penyaring baru ({a.batas} W)", "mati": "Tanpa penyaring"}
        for ax, m in zip(axs, MODE):
            M = [[100 * hasil[m][b][s] / sum(hasil[m][b].values()) for s in STATUS] for b in baris]
            ax.imshow(M, cmap="Greens", vmin=0, vmax=100)
            for y, row in enumerate(M):
                for x, v in enumerate(row):
                    ax.text(x, y, f"{v:.0f}%", ha="center", va="center",
                            color="white" if v > 60 else "black", fontsize=9)
            ax.set_xticks(range(len(STATUS)), STATUS, fontsize=8)
            ax.set_yticks(range(len(baris)), baris, fontsize=8)
            ax.set_title(judul[m], fontsize=10)
            ax.set_xlabel("Status terdeteksi")
        axs[0].set_ylabel("Kondisi sebenarnya")
        fig.tight_layout()
        fig.savefig("matriks_kebingungan.png", dpi=200)
        print("Grafik: matriks_kebingungan.png")
    except ImportError:
        print("(pip install matplotlib untuk membuat grafik)")


if __name__ == "__main__":
    main()
