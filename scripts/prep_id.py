#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Buat perangkat jadi Indonesia di sumbernya, lalu kembalikan ke GMS.

MuMu Player 12 keluar sebagai FarEasTone (MCC 302, Taiwan), jadi GMS menurunkan
device_country=ca dari gsm.*.iso-country. Urutannya penting: prop dulu, database
kedua, lalu ownership file dikembalikan supaya GMS bisa membukanya.

Jalankan SETIAP kali perangkat boot: setprop gsm.* tidak persisten.

    ADB_PATH=/path/to/adb python prep_id.py
"""

import os
import subprocess
import sys
import time

ADB = os.environ.get(
    "ADB_PATH",
    r"C:\Program Files\Netease\MuMuPlayer\nx_device\12.0\shell\adb.exe",
)
DB = "/data/data/com.google.android.gsf/databases/gservices.db"
GSF_UID = "u0_a12"  # com.google.android.gsf; cek ulang kalau ROM berbeda

PROPS = {
    "gsm.sim.operator.iso-country": "id",
    "gsm.operator.iso-country": "id",
    "gsm.sim.operator.numeric": "51010",
    "gsm.operator.numeric": "51010",
    "gsm.sim.operator.alpha": "Telkomsel",
    "gsm.operator.alpha": "Telkomsel",
}


def sh(cmd, timeout=120):
    try:
        r = subprocess.run([ADB, "shell", cmd], capture_output=True, timeout=timeout)
        return (r.stdout + r.stderr).decode("utf-8", "ignore").strip()
    except subprocess.TimeoutExpired:
        return "(timeout)"


def su(cmd):
    return sh("su -c '" + cmd.replace("'", "'\\''") + "'")


def wait_boot(limit=300):
    print("=== menunggu boot_completed ===")
    start = time.time()
    while time.time() - start < limit:
        if sh("getprop sys.boot_completed").strip() == "1":
            print("  boot selesai setelah %.0fs" % (time.time() - start))
            return True
        time.sleep(5)
    print("  TIDAK boot dalam %ds" % limit)
    return False


def read_country():
    return su(
        'sqlite3 %s "select value from main where name=\'device_country\';"' % DB
    ) or "?"


def main():
    if not os.path.isfile(ADB):
        sys.exit("adb tidak ditemukan: %s (set ADB_PATH)" % ADB)

    wait_boot()
    time.sleep(10)

    print("\n=== cek root ===")
    ident = sh("id")
    print("  " + (ident or "?"))
    if "uid=0" not in ident and "uid=2000" not in ident:
        print("  peringatan: root belum aktif; `su -c` akan gagal")

    print("\n=== set prop SIM ===")
    for key, value in PROPS.items():
        su("setprop %s %s" % (key, value))
        print("  %-32s = %s" % (key, sh("getprop " + key)))

    print("\n=== hentikan GMS / Play / GSF ===")
    for pkg in ("com.android.vending", "com.google.android.gms", "com.google.android.gsf"):
        su("am force-stop " + pkg)
    time.sleep(5)

    print("\n=== tulis device_country = id ===")
    print("  sebelum: " + read_country())

    # file harus bisa ditulis shell saat diedit, lalu diserahkan balik ke GMS
    su("chmod 660 " + DB)
    su("sqlite3 %s \"update main set value='id' where name='device_country';\"" % DB)
    # baris bisa saja belum ada sama sekali
    if "id" not in read_country():
        su("sqlite3 %s \"insert into main(name,value) values('device_country','id');\"" % DB)

    print("  sesudah: " + read_country())

    print("\n=== kembalikan ownership supaya GMS bisa membuka ===")
    su("chown %s:%s %s" % (GSF_UID, GSF_UID, DB))
    su("chmod 660 " + DB)
    su("chown %s:%s %s-journal" % (GSF_UID, GSF_UID, DB))
    print("  " + (su("ls -l " + DB) or "?"))

    print("\n=== panaskan GMS + Play ===")
    sh("am start -a android.intent.action.VIEW "
       "-d https://play.google.com/store/account/subscriptions")
    time.sleep(25)

    print("\n=== keadaan negara akhir ===")
    print("  device_country = " + read_country())
    print("  sim iso        = " + sh("getprop gsm.sim.operator.iso-country"))
    print("  play country   = " + (
        su("grep -oE 'account-play-country[^<]*<[^<]*' "
           "/data/data/com.android.vending/shared_prefs/finsky.xml") or "?"))

    print("\nKalau play country belum ID: hapus akun Google dari perangkat, "
          "pasang ulang, lalu cek lagi.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
