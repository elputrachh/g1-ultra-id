# Google AI Ultra via Google One — jalur Indonesia

Riset: bagaimana langganan **Google AI Ultra (30 TB)** bisa aktif di akun Google Indonesia
lewat Play Billing item-level replacement, dan kenapa jalur ini gagal kalau negara akun
belum sinkron.

Repo ini berisi **alat bantu + catatan lapangan**, bukan installer ajaib. Semua langkah
pembayaran tetap manual: skrip hanya membuka kasir Play dengan parameter tertentu.

---

## Hasil yang tercapai

Satu run penuh di MuMu Player 12 (Android 12, x86_64, root), akun Indonesia.

| Tahap | Item di langganan | Biaya saat itu |
|---|---|---|
| 1 | `g1.30gb` + `g1.workspace_addon` | **Rp 46.500 + pajak** |
| 2 | `g1.30gb` + `g1.ai.pro` | **Rp 0** |
| 3 | `g1.ai.pro` (+ `g1.30gb` berakhir 4 Jan 2027) | **Rp 0** |
| Tagihan berikutnya | Ultra saja | Rp 3.399.000 pada 4 Jan 2027 |

Kondisi akhir yang terbaca di tiga tempat:

```
Google One app
  Paket saat ini: Google AI Ultra

Play — Kelola langganan
  Google One
  Google AI Ultra (30 TB) + 30 GB
  Pembayaran berikutnya: Rp 3.399.000 pada 4 Jan 2027
  Pemberitahuan: Paket Anda akan berubah pada 4 Jan 2027
   • 30 GB — Berakhir pada 4 Jan 2027
   • Google AI Ultra (30 TB)

Play — library.db
  doc_id      : subs:com.google.android.apps.subscriptions.red:g1.ai.pro
  productIds  : ["g1.ai.pro", "g1.30gb"]
  purchaseState: 0
  autoRenewing: true
```

**Total uang keluar sampai Ultra aktif: Rp 46.500 + pajak.** Tagihan penuh baru jatuh
pada siklus berikutnya.

Rantai buktinya — kasir tiap tahap, halaman Play, dan app Google One — ada di
[`docs/EVIDENCE.md`](docs/EVIDENCE.md).

| | | |
|---|---|---|
| ![Kasir tahap 2](docs/img/01-cashier-stage2.jpg) | ![Kasir tahap 3](docs/img/02-cashier-stage3.jpg) | ![Google One](docs/img/05-google-one-app.jpg) |
| tahap 2 — add-on → Ultra, Rp 0 | tahap 3 — lepas 30 GB, Rp 0 | tier resolve jadi Ultra |

---

## Kenapa ini bisa

Play Billing 9.1.0 punya API yang jarang dipakai: **item-level replacement**.

```java
BillingFlowParams.ProductDetailsParams.newBuilder()
    .setProductDetails(ultraDetails)
    .setOfferToken(ultraOfferToken)
    .setSubscriptionProductReplacementParams(
        SubscriptionProductReplacementParams.newBuilder()
            .setOldProductId("g1.workspace_addon")
            .setReplacementMode(ReplacementMode.WITHOUT_PRORATION)   // = 3
            .build())
    .build();
```

`WITHOUT_PRORATION` artinya: **ganti item sekarang, jangan hitung selisih harga, tagih
mulai siklus berikutnya.** Itulah kenapa Rp 0.

Trik tiga tahapnya:

1. **Tahap 1** — beli `g1.30gb` + `g1.workspace_addon` dalam **satu** transaksi.
   Dua item dalam satu langganan adalah syarat mutlak; item yang tidak pernah ada di
   langganan tidak bisa dijadikan `replaceFrom`.
2. **Tahap 2** — pertahankan `g1.30gb`, ganti `g1.workspace_addon` → `g1.ai.pro`
   dengan `WITHOUT_PRORATION`. Ultra masuk, tanpa tagihan.
3. **Tahap 3** — pertahankan `g1.ai.pro`, lepas `g1.30gb`. Play menandai 30 GB
   "berakhir pada tanggal siklus berikutnya" dan paket resolve jadi **Google AI Ultra**
   murni.

Tanpa tahap 3, Google One membaca paketnya sebagai `Lite + add-on`, dan Google AI
(Antigravity, Gemini) tetap menganggap akun itu free tier. Ini yang bikin banyak orang
mengira triknya gagal padahal Play sudah bilang Ultra.

Detail teknis lengkap: [`docs/MECHANISM.md`](docs/MECHANISM.md)

---

## Gerbang sebenarnya: negara

Parameter billing-nya gampang. Yang menghabiskan waktu justru ini:

> `responseCode 3` = `BILLING_UNAVAILABLE` di setiap checkout, dengan pesan Play:
> *"Perbarui setelan akun Play Anda agar negara Play yang dipilih sesuai dengan negara
> tempat tinggal Anda."*

Penyebabnya: **empat lapis negara harus sepakat**, dan satu saja beda — checkout ditolak.

| Lapis | Letak | Nilai target |
|---|---|---|
| SIM / operator | `getprop gsm.*` | `id`, MCC-MNC `51010` (Telkomsel) |
| GMS device country | `gservices.db` → `main.device_country` | `id` |
| Play account country | `finsky.xml` → `account-play-country<email>` | `ID` |
| Payments profile + IP keluar | Google Payments, jaringan | Indonesia |

Kuncinya: **Play menulis cache negara akun pada saat akun ditambahkan ke perangkat.**
Kalau akun dipasang selagi perangkat masih `ca`, cache-nya terkunci di `CA` dan
mengubah prop belakangan tidak memperbaikinya. Akun harus dilepas dan dipasang ulang
setelah semua lapis beres.

Prosedur lengkap: [`docs/COUNTRY-ID.md`](docs/COUNTRY-ID.md)

---

## Prasyarat

- MuMu Player 12 (atau emulator Android 10+ lain) dengan **root** aktif
- Akun Google dengan negara Play = Indonesia, metode bayar Indonesia
- Python 3.9+
- `frida` **16.x** — versi 17 menghapus Java bridge, skrip tidak jalan
  ```bash
  pip install "frida>=16,<17"
  ```
- `frida-server` untuk ABI perangkat (x86_64 untuk MuMu)
- Toolkit upstream: [`RX-003/g1-multiline-research`](https://github.com/RX-003/g1-multiline-research)
  — repo ini **tidak** mendistribusikan ulang `module_910.apk` maupun `FRIDA_JS`.
  Taruh `multiline_ultra.py` dan `modules/module_910.apk` dari upstream ke folder kerja
  yang sama dengan skrip di sini.

---

## Struktur repo

```
.
├── README.md
├── docs/
│   ├── MECHANISM.md        anatomi item-level replacement + tabel responseCode
│   ├── COUNTRY-ID.md       menyamakan 4 lapis negara ke Indonesia
│   ├── REPEAT-RUN.md       ulangi seluruh rantai di akun baru, dengan gerbang cek
│   ├── TROUBLESHOOTING.md  kegagalan yang sudah ditemui di lapangan
│   ├── EVIDENCE.md         rantai bukti: kasir, Play, app Google One
│   └── img/                screenshot tersensor (nama akun & avatar diblur)
├── scripts/
│   ├── requirements.txt
│   ├── prep_id.py          set SIM props + device_country setelah boot
│   ├── dump_sub.py         baca isi library.db Play apa adanya
│   ├── stage2_ultra.py     tahap 2 — addon -> Ultra
│   └── stage3_strip.py     tahap 3 — lepas 30 GB
├── tools/
│   └── make_evidence.py    siapkan screenshot bukti + sensor identitas
└── LICENSE
```

Skrip di `scripts/` mengimpor `multiline_ultra` (upstream). Taruh keduanya seatap.

---

## Alur singkat

```bash
# 1. perangkat jadi Indonesia dulu, baru akun dipasang
python scripts/prep_id.py

# 2. buka Play, lepas akun Google, pasang ulang, verifikasi negara
adb shell "dumpsys account | grep 'Account {name='"

# 3. tahap 1 (dua item sekaligus) — lewat toolkit upstream
python plan_a_menu.py        # pilih 3  ->  "initial"
#    atau langsung: python multiline_ultra.py --stage initial

# 4. tahap 2
python scripts/stage2_ultra.py 900

# 5. tahap 3
python scripts/stage3_strip.py 900

# 6. verifikasi
python scripts/dump_sub.py
```

Setiap skrip tahap hanya **membuka kasir**. Nominal harus dibaca dan tombol bayar
harus ditekan manusia. Skrip menahan sesi Frida tetap hidup selama jendela tunggu,
karena `ProxyBillingActivity` mati kalau proses Google One dilepas di tengah flow.

---

## Tabel `responseCode`

| Kode | Nama | Arti di lapangan |
|---|---|---|
| 0 | `OK` | langganan jadi |
| 1 | `USER_CANCELED` | kasir ditutup |
| 2 | `SERVICE_UNAVAILABLE` | jaringan / Play lagi rewel |
| 3 | `BILLING_UNAVAILABLE` | **negara akun tidak cocok** |
| 4 | `ITEM_UNAVAILABLE` | SKU tidak dijual di negara akun |
| 5 | `DEVELOPER_ERROR` | parameter item replacement tidak valid |
| 6 | `ERROR` | langganan menolak plan change (mis. non-renewing) |

Kalau tahap 2 atau 3 balik dengan dialog:

> *"Kami tidak dapat mengubah paket langganan Anda."*

itu bukan `responseCode` — itu UI builder Play menolak lebih awal. Penyebab yang sudah
terbukti: `replaceFrom` menunjuk item yang **tidak ada** di langganan, atau mencoba
mengganti **base item** (base item menentukan tier, tidak bisa di-replace).

---

## Biaya dan pembatalan

- Ultra aktif sejak hari transaksi, tagihan pertama jatuh pada tanggal siklus
  berikutnya (di run ini: 4 Jan 2027).
- Kalau tidak ingin lanjut, **batalkan sebelum tanggal itu**: Ultra tetap terpakai
  sampai akhir periode, tidak ada tagihan baru.
- Pembatalan: Play → Langganan → Google One → Batalkan langganan.

---

## Lisensi dan kredit

Skrip di repo ini: MIT (lihat [`LICENSE`](LICENSE)).

Mekanisme item-level replacement, `FRIDA_JS`, dan `module_910.apk` berasal dari
[`RX-003/g1-multiline-research`](https://github.com/RX-003/g1-multiline-research).
Repo ini hanya menambahkan lapisan yang tidak ada di sana: **penyelarasan negara
Indonesia** dan alat verifikasi.
