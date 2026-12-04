#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Baca isi langganan langsung dari library.db Play, apa adanya.

Play menulis dua bentuk: `productIds: [...]` (array) di versi baru, dan
`productId: "g1.30gb.1month_eft"` (tunggal) di versi lama. Keduanya diterima.

    ADB_PATH=/path/to/adb python dump_sub.py
"""

import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

ADB = os.environ.get(
    "ADB_PATH",
    r"C:\Program Files\Netease\MuMuPlayer\nx_device\12.0\shell\adb.exe",
)
DB_ON_DEVICE = "/data/data/com.android.vending/databases/library.db"
DB_REMOTE = "/data/local/tmp/ultra_library.db"
DB_LOCAL = Path("library.db")


def sh(*args, timeout=120):
    r = subprocess.run([ADB] + list(args), capture_output=True, timeout=timeout)
    return (r.stdout + r.stderr).decode("utf-8", "ignore").strip()


def pull_db():
    sh("shell", "su -c 'cp %s %s; chmod 666 %s'" % (DB_ON_DEVICE, DB_REMOTE, DB_REMOTE))
    out = sh("pull", DB_REMOTE, str(DB_LOCAL))
    if not DB_LOCAL.is_file() or DB_LOCAL.stat().st_size == 0:
        raise RuntimeError("gagal menarik library.db: %s" % out)


def rows():
    pull_db()
    con = sqlite3.connect(str(DB_LOCAL))
    try:
        return con.execute(
            "select doc_id, inapp_purchase_data from ownership where doc_id like 'subs:%'"
        ).fetchall()
    finally:
        con.close()


def normalise(doc_id, raw):
    """Kembalikan (produk, token, order) dari payload apa pun bentuknya."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return None

    products = data.get("productIds") or []
    if not products and data.get("productId"):
        products = [data["productId"]]
    if not products:
        products = [doc_id.rsplit(":", 1)[-1]]

    token = data.get("purchaseToken") or ""
    if not token:
        return None
    return {
        "doc_id": doc_id,
        "products": products,
        "purchaseToken": token,
        "orderId": data.get("orderId", ""),
        "autoRenewing": data.get("autoRenewing"),
        "raw": data,
    }


def main():
    found = rows()
    if not found:
        print("tidak ada baris 'subs:' di library.db")
        print("kalau baru membayar, tunggu 15-30 detik lalu ulangi")
        return 1

    active = 0
    for doc_id, raw in found:
        row = normalise(doc_id, raw)
        if not row:
            print("\n=== %s ===\n(tidak terbaca)" % doc_id)
            continue
        active += 1
        print("\n=== %s ===" % doc_id)
        print("  products     : %s" % ",".join(row["products"]))
        print("  orderId      : %s" % row["orderId"])
        print("  autoRenewing : %s" % row["autoRenewing"])
        print("  token        : %s..." % row["purchaseToken"][:22])
        print("  raw          :")
        print(json.dumps(row["raw"], indent=4, ensure_ascii=False))

    print("\n%d langganan terbaca" % active)
    return 0


if __name__ == "__main__":
    sys.exit(main())
