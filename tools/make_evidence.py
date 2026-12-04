#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Siapkan screenshot bukti untuk docs/img/.

- salin dari folder capture
- sensor nama akun + avatar (identitas pribadi) dengan kotak gelap
- simpan sebagai JPEG kualitas 88

Jalankan dari root repo:  python tools/make_evidence.py
"""

import os
from pathlib import Path

from PIL import Image, ImageDraw

SRC = Path(os.environ.get("CAPTURE_DIR", r"C:\Users\user\AppData\Local\Temp\opencode"))
OUT = Path(__file__).resolve().parent.parent / "docs" / "img"

# (nama sumber, nama keluar, kotak sensor)
#
# Kotak dinyatakan dalam piksel absolut: (x0, y0, x1, y1).
# Koordinat diambil dari tangkapan 1080x1920 (potret) dan 1920x1080 (lanskap).
PORTRAIT = [(940, 40, 1060, 160), (200, 180, 940, 280)]   # avatar, sapaan+nama
LANDSCAPE = [(1780, 30, 1900, 150), (440, 150, 1160, 260)]

JOBS = [
    ("ag1.jpg", "01-cashier-stage2.jpg", PORTRAIT),
    ("al1.jpg", "02-cashier-stage3.jpg", PORTRAIT),
    ("ai1.jpg", "03-play-subscriptions.jpg", []),
    ("am1.jpg", "04-play-manage.jpg", []),
    ("an1.jpg", "05-google-one-app.jpg", LANDSCAPE),
    ("ac1.jpg", "06-cannot-change-plan.jpg", PORTRAIT),
]

FILL = (18, 18, 18)


def redact(image, boxes):
    if not boxes:
        return image
    draw = ImageDraw.Draw(image)
    for box in boxes:
        draw.rectangle(box, fill=FILL)
    return image


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    made = []
    for src_name, out_name, boxes in JOBS:
        src = SRC / src_name
        if not src.is_file():
            print("LEWAT %s (tidak ada)" % src_name)
            continue
        dst = OUT / out_name
        with Image.open(src) as img:
            img = img.convert("RGB")
            img = redact(img, boxes)
            img.save(dst, "JPEG", quality=88, optimize=True)
        made.append((out_name, dst.stat().st_size))
        print("  %-28s %6d byte" % (out_name, dst.stat().st_size))
    print("\n%d gambar di %s" % (len(made), OUT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
