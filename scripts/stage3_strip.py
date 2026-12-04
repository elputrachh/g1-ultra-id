#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tahap 3 - lepas g1.30gb, sisakan g1.ai.pro saja.

Selama 30 GB masih menempel, Google One membaca paketnya sebagai "Lite + add-on"
dan Google AI tetap memberi kuota free tier. Tahap inilah yang membalik tier-nya.

Play menandai 30 GB "berakhir pada <tanggal siklus berikutnya>"; item set di
library.db masih memuat keduanya sampai tanggal itu tiba. Itu normal.

    ADB_PATH=/path/to/adb python stage3_strip.py 900
"""

import sys
import time

import dump_sub
import multiline_ultra as M

HOLD_SECONDS = int(sys.argv[1]) if len(sys.argv) > 1 else 900


def main():
    M.configure_console()

    purchases = [dump_sub.normalise(d, r) for d, r in dump_sub.rows()]
    purchases = [p for p in purchases if p]
    print("=== langganan aktif ===")
    for row in purchases:
        print("  %s | %s" % (",".join(row["products"]), row["orderId"]))

    target = next((p for p in purchases if M.ULTRA_SKU in p["products"]), None)
    if not target:
        raise M.StateError(
            "tidak ada langganan berisi %s; selesaikan tahap 2 dulu" % M.ULTRA_SKU
        )
    if M.BASE_SKU not in target["products"]:
        print("\nSudah bersih: hanya %s. Tidak ada yang perlu dilepas." % M.ULTRA_SKU)
        return 0

    old_token = target["purchaseToken"]
    print("\nsumber : %s" % ",".join(target["products"]))
    print("token  : %s..." % old_token[:18])

    with M.FridaBridge(timeout=120) as bridge:
        offers = bridge.query([M.ULTRA_SKU, M.BASE_SKU])
        M.print_offers(offers)
        ultra = M.select_regular_offer(offers, M.ULTRA_SKU)

        message = {
            "action": "launch",
            "stage": "strip-base",
            "oldToken": old_token,
            "items": [
                {"product": M.ULTRA_SKU, "offerToken": ultra["token"], "keep": True},
            ],
            "expectedProducts": [M.ULTRA_SKU],
        }

        print("\n" + "=" * 60)
        print("TAHAP 3: lepas %s, sisakan %s" % (M.BASE_SKU, M.ULTRA_SKU))
        print("  offer Ultra: %s" % (ultra.get("id") or "(reguler)"))
        print("-" * 60)

        launched = bridge.launch(message)
        print("  [launch] %s" % launched)
        if launched.get("code") != 0:
            raise M.StateError("gagal membuka kasir: %s" % launched)

        print("\nKasir terbuka. Nominal harus Rp 0.")
        print("Menahan sesi %d detik; tekan bayar di emulator kapan pun." % HOLD_SECONDS)

        deadline = time.time() + HOLD_SECONDS
        while time.time() < deadline:
            time.sleep(10)
            live = [dump_sub.normalise(d, r) for d, r in dump_sub.rows()]
            for row in live:
                if not row:
                    continue
                # Play TIDAK membuang g1.30gb dari productIds pada saat pembayaran;
                # item itu baru dicabut pada tanggal siklus berikutnya. Yang berubah
                # sekarang adalah doc_id: suffix-nya pindah ke item yang jadi utama.
                if row["doc_id"].rsplit(":", 1)[-1] != M.ULTRA_SKU:
                    continue
                print("\nBERHASIL: %s sudah jadi item utama langganan." % M.ULTRA_SKU)
                print("  doc_id   = %s" % row["doc_id"])
                print("  products = %s (30 GB berakhir di siklus berikutnya)"
                      % ",".join(row["products"]))
                print("  order    = %s" % row["orderId"])
                return 0

        print("\nJendela tunggu habis. Cek dengan dump_sub.py kalau sudah membayar.")
        print("Ingat: 30 GB tetap tercantum sampai tanggal siklus berikutnya.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
