#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tahap 2 - pertahankan g1.30gb, ganti g1.workspace_addon menjadi g1.ai.pro.

Prasyarat: langganan sudah berisi g1.30gb DAN g1.workspace_addon (tahap 1).
Kalau add-on belum ada, Play menjawab "Kami tidak dapat mengubah paket langganan
Anda" - dan itu bukan bug skrip ini.

Skrip hanya MEMBUKA kasir. Nominal harus dibaca dan tombol bayar harus ditekan
manusia. Sesi Frida ditahan hidup selama jendela tunggu, karena
ProxyBillingActivity mati bersama proses Google One kalau host melepas sesi.

    ADB_PATH=/path/to/adb python stage2_ultra.py 900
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

    target = next(
        (p for p in purchases
         if M.BASE_SKU in p["products"] and M.GMAIL_SKU in p["products"]),
        None,
    )
    if not target:
        raise M.StateError(
            "butuh langganan berisi %s + %s; selesaikan tahap 1 dulu"
            % (M.BASE_SKU, M.GMAIL_SKU)
        )

    old_token = target["purchaseToken"]
    print("\nsumber : %s" % ",".join(target["products"]))
    print("token  : %s..." % old_token[:18])

    with M.FridaBridge(timeout=120) as bridge:
        offers = bridge.query([M.BASE_SKU, M.GMAIL_SKU, M.ULTRA_SKU])
        M.print_offers(offers)
        ultra = M.select_regular_offer(offers, M.ULTRA_SKU)
        base = M.select_regular_offer(offers, M.BASE_SKU)

        message = {
            "action": "launch",
            "stage": "add-ultra",
            "oldToken": old_token,
            "items": [
                {"product": M.BASE_SKU, "offerToken": base["token"], "keep": True},
                {
                    "product": M.ULTRA_SKU,
                    "offerToken": ultra["token"],
                    "keep": False,
                    "replaceFrom": M.GMAIL_SKU,
                    "replacementMode": M.WITHOUT_PRORATION,
                },
            ],
            "expectedProducts": [M.BASE_SKU, M.ULTRA_SKU],
        }

        print("\n" + "=" * 60)
        print("TAHAP 2: %s tetap, %s -> %s (WITHOUT_PRORATION)"
              % (M.BASE_SKU, M.GMAIL_SKU, M.ULTRA_SKU))
        print("  offer Ultra: %s" % (ultra.get("id") or "(reguler)"))
        print("-" * 60)

        launched = bridge.launch(message)
        print("  [launch] %s" % launched)
        if launched.get("code") != 0:
            raise M.StateError("gagal membuka kasir: %s" % launched)

        print("\nKasir terbuka. Nominal harus Rp 0 (tanpa prorasi).")
        print("Menahan sesi %d detik; tekan bayar di emulator kapan pun." % HOLD_SECONDS)

        deadline = time.time() + HOLD_SECONDS
        while time.time() < deadline:
            time.sleep(10)
            live = [dump_sub.normalise(d, r) for d, r in dump_sub.rows()]
            for row in live:
                if row and M.ULTRA_SKU in row["products"]:
                    print("\nBERHASIL: %s sudah ada di langganan." % M.ULTRA_SKU)
                    print("  products = %s" % ",".join(row["products"]))
                    print("  order    = %s" % row["orderId"])
                    return 0

        print("\nJendela tunggu habis. Jalankan dump_sub.py kalau sudah membayar.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
