# Bukti

Semua tangkapan layar dari satu run berurutan di MuMu Player 12, akun Google Indonesia.
Nama akun dan avatar disensor; tidak ada order ID, token, atau nomor kartu yang terlihat.

Tanggal transaksi: **4 Desember 2026**.

---

## 1. Kasir tahap 2 — add-on diganti Ultra, tagihan hari ini nol

![Kasir tahap 2](img/01-cashier-stage2.jpg)

```
30 GB + Google AI Ultra (30 TB)
Tagihan mendatang
  Dimulai pada 4 Jan 2027        Rp 3.413.500/month + pajak
    30 GB                        Rp 14.500
    Google AI Ultra (30 TB)      Rp 3.399.000
Berlangganan di Play
  • Anda menghapus Gmail Professional Add On dari langganan Anda
```

Tiga hal yang dibuktikan gambar ini:

- Item set-nya **dua item** — 30 GB tetap, Ultra masuk menggantikan add-on.
- Tidak ada baris "tagihan hari ini". Play menghitung ulang mulai siklus berikutnya,
  bukan sekarang — inilah efek `WITHOUT_PRORATION`.
- Baris "Anda menghapus Gmail Professional Add On" adalah konfirmasi bahwa
  `replaceFrom: g1.workspace_addon` benar-benar dipakai.

---

## 2. Kasir tahap 3 — 30 GB dilepas, Ultra jadi item utama

![Kasir tahap 3](img/02-cashier-stage3.jpg)

```
Google AI Ultra (30 TB)
  Dimulai pada 4 Jan 2027        Rp 3.399.000/month + pajak
  • Tagihan pertama akan dilakukan pada 4 Jan 2027
  • Anda menghapus 30 GB dari langganan Anda
```

Perhatikan latar belakangnya: app Google One **masih** menampilkan
`Lite (30 GB)` dan tombol `Upgrade` walaupun kasir Play sudah menulis
`Google AI Ultra (30 TB)`. Itu bukan kontradiksi — app membaca cache lokal, Play
membaca server. Bagian ini yang bikin banyak orang mengira triknya gagal.

---

## 3. Play → Langganan — setelah tahap 2

![Play langganan](img/03-play-subscriptions.jpg)

```
Aktif
Google One
30 GB + Google AI Ultra (30 TB)
Pembayaran berikutnya: Rp 3.413.500 pada 4 Jan 2027

Paket Anda termasuk:
 ✓ Penyimpanan yang diperluas di Drive, Gmail, dan Foto
 ✓ Dukungan langsung dari pakar Google
 ✓ Manfaat anggota eksklusif
```

Halaman ini membaca server, bukan cache app. Status `Aktif` dengan Ultra tercantum
berarti langganan benar-benar terbentuk di sisi Google.

---

## 4. Play → Kelola langganan — setelah tahap 3

![Kelola langganan](img/04-play-manage.jpg)

```
Google One
Google AI Ultra (30 TB) + 30 GB
Pembayaran berikutnya: Rp 3.399.000 pada 4 Jan 2027

Pemberitahuan — Perubahan paket
Paket Anda akan berubah pada 4 Jan 2027

Paket
 • 30 GB — Berakhir pada 4 Jan 2027
 • Google AI Ultra (30 TB)

Metode pembayaran utama: Mastercard-4667
Metode pembayaran cadangan: Aktif
```

`30 GB — Berakhir pada 4 Jan 2027` adalah cara Play menyatakan item yang dilepas:
dicabut pada akhir siklus berjalan, bukan seketika. Karena itu `library.db` masih
memuat `g1.30gb` sampai tanggal itu.

---

## 5. App Google One — tier resolve jadi Ultra

![Google One app](img/05-google-one-app.jpg)

```
Paket saat ini
Google AI Ultra
Menjadi pelanggan sejak 4 Desember 2026
[ Kelola ]        ← sebelumnya tombol ini "Upgrade"
```

Ini bukti penutup bahwa tahap 3 memang perlu. Dengan item set
`{g1.30gb, g1.ai.pro}`, kartu ini masih menulis `Lite (30 GB)` + `Upgrade`.
Setelah `g1.30gb` dilepas, barulah berubah jadi `Google AI Ultra` + `Kelola`.

Kotak `Storage` dan `Clean up` di bawah menampilkan `Unable to load`. Itu cache app
untuk angka kuota, bukan status langganan — kuota sebenarnya dibaca dari server Drive.

---

## 6. Penolakan yang jadi patokan troubleshooting

![Tidak dapat mengubah paket](img/06-cannot-change-plan.jpg)

```
Error
Kami tidak dapat mengubah paket langganan Anda. Kelola langganan
```

Dialog ini muncul **sebelum** billing dipanggil, jadi tidak ada `responseCode` di
logcat. Dua penyebab yang terbukti di lapangan:

- `replaceFrom` menunjuk item yang tidak ada di langganan (mis. add-on belum dibeli).
- `replaceFrom` menunjuk base item (`g1.30gb`), yang tidak boleh diganti.

Detail: [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md).

---

## Rangkuman uang

| Tahap | Item setelah selesai | Dibayar saat itu |
|---|---|---|
| 1 | `g1.30gb` + `g1.workspace_addon` | **Rp 46.500 + pajak** |
| 2 | `g1.30gb` + `g1.ai.pro` | Rp 0 |
| 3 | `g1.ai.pro` (+ `g1.30gb` berakhir 4 Jan 2027) | Rp 0 |

Tagihan penuh pertama: **4 Jan 2027, Rp 3.399.000**. Tidak ada tagihan lain di
antaranya.

---

## Yang tidak ada di repo ini

Tangkapan kasir tahap 1 tidak disimpan — layar itu memuat nomor kartu dan nama pemegang
kartu, dan tidak ada gunanya dipublikasikan. Bukti tahap 1 yang tersedia berbentuk data:

```
doc_id        : subs:com.google.android.apps.subscriptions.red:g1.30gb
productIds    : ["g1.30gb", "g1.workspace_addon"]
orderId       : SOP.3309-5704-2395-29675
purchaseState : 0
```

Formatnya sama dengan yang dibaca [`scripts/dump_sub.py`](../scripts/dump_sub.py).

`module_910.apk` dan `multiline_ultra.py` juga tidak disertakan — keduanya milik
[`RX-003/g1-multiline-research`](https://github.com/RX-003/g1-multiline-research).
