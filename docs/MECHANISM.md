# Mekanisme

Dokumen ini menjelaskan apa yang sebenarnya terjadi di balik tiga tahap, supaya kalau
ada langkah yang gagal, kamu tahu bagian mana yang rusak.

---

## 1. Item-level replacement

Sejak Play Billing 9.x, satu langganan bisa berisi **beberapa produk** (multi-item
subscription). API-nya:

```java
BillingFlowParams.ProductDetailsParams.newBuilder()
    .setProductDetails(productDetails)
    .setOfferToken(offerToken)
    .setSubscriptionProductReplacementParams(
        SubscriptionProductReplacementParams.newBuilder()
            .setOldProductId("g1.workspace_addon")
            .setReplacementMode(ReplacementMode.WITHOUT_PRORATION)
            .build())
    .build();
```

Dua kelas kunci yang harus ada di runtime:

- `com.android.billingclient.api.SubscriptionProductReplacementParams`
- `BillingFlowParams.ProductDetailsParams#setSubscriptionProductReplacementParams`

Kalau kelas pertama tidak ada, skrip langsung berhenti dengan:

```
Plan A 需要 Billing 9.1.0 Item 级替换 API
```

Itu tanda `module_910.apk` tidak ter-load.

### ReplacementMode

| Konstanta | Nilai | Perilaku |
|---|---|---|
| `WITHDRAW` | 1 | lepas item, kredit prorasi dikembalikan |
| `CHARGE_PRORATED_PRICE` | 2 | tagih selisih sekarang |
| **`WITHOUT_PRORATION`** | **3** | **ganti sekarang, tagih mulai siklus berikutnya** |
| `CHARGE_FULL_PRICE` | 4 | tagih penuh di muka |
| `DEFERRED` | 5 | tunda sampai siklus berikutnya |
| `KEEP_EXISTING` | 6 | pertahankan item apa adanya |

Yang dipakai di sini: `3` untuk penggantian, `6` untuk item yang dipertahankan.
`3` adalah inti triknya — item Ultra masuk hari ini, tidak ada uang yang berpindah.

---

## 2. Bentuk pesan tiap tahap

### Tahap 1 — bikin langganan dua item

```json
{
  "items": [
    {"product": "g1.30gb",            "offerToken": "<T1>", "keep": false},
    {"product": "g1.workspace_addon", "offerToken": "<T2>", "keep": false}
  ],
  "expectedProducts": ["g1.30gb", "g1.workspace_addon"],
  "oldToken": ""
}
```

Tanpa `oldToken` → Play memperlakukannya sebagai pembelian baru. Di kasir muncul:

```
30 GB + Gmail Professional Add On
Rp 46.500/month + pajak
  30 GB                  Rp 14.500
  Gmail Professional Add On  Rp 32.000
```

### Tahap 2 — ganti add-on jadi Ultra

```json
{
  "items": [
    {"product": "g1.30gb", "keep": true},
    {"product": "g1.ai.pro", "offerToken": "<T3>", "keep": false,
     "replaceFrom": "g1.workspace_addon", "replacementMode": 3}
  ],
  "expectedProducts": ["g1.30gb", "g1.ai.pro"],
  "oldToken": "<TOKEN_1>"
}
```

Kasir:

```
30 GB + Google AI Ultra (30 TB)
Dimulai pada 4 Jan 2027   Rp 3.413.500/month + pajak
 • Anda menghapus Gmail Professional Add On dari langganan Anda
```

Tidak ada baris "tagihan hari ini" — karena tidak ada tagihan hari ini.

### Tahap 3 — lepas base item

```json
{
  "items": [
    {"product": "g1.ai.pro", "offerToken": "<T3>", "keep": true}
  ],
  "expectedProducts": ["g1.ai.pro"],
  "oldToken": "<TOKEN_2>"
}
```

Kasir:

```
Google AI Ultra (30 TB)
Dimulai pada 4 Jan 2027   Rp 3.399.000/month + pajak
 • Tagihan pertama akan dilakukan pada 4 Jan 2027
 • Anda menghapus 30 GB dari langganan Anda
```

Item yang **tidak dikirim** di daftar = dilepas. Item dengan `keep: true` = dipertahankan
apa adanya.

---

## 3. Tiga jebakan yang sudah terbukti

### Base item tidak bisa di-replace

Mencoba `replaceFrom: "g1.30gb"` → dialog:

> *"Kami tidak dapat mengubah paket langganan Anda."*

Base item menentukan tier langganan. Play tidak mengizinkannya diganti; yang bisa
diganti adalah item tambahan. Karena itu `g1.workspace_addon` harus ada lebih dulu.

### `replaceFrom` wajib ada di langganan

Mengirim `replaceFrom` untuk item yang tidak pernah dibeli → dialog yang sama.
Tidak ada jalan pintas "add-on langsung": Play menolak menambahkan item baru ke
langganan yang sudah berjalan lewat flow ini.

### Tanpa tahap 3, tier tidak berubah

Dengan item set `{g1.30gb, g1.ai.pro}`, Google One membaca paketnya sebagai
`Lite + add-on`. Google AI (Antigravity, Gemini) tetap memberi kuota free tier walaupun
Play sudah bilang Ultra. Setelah 30 GB dilepas, barulah kartu di app Google One berubah
dari `Lite (30 GB)` + tombol `Upgrade` menjadi `Google AI Ultra` + tombol `Kelola`.

---

## 4. Bagaimana Play mencatatnya

`library.db` (di `/data/data/com.android.vending/databases/`), tabel `ownership`.
Satu baris per langganan, `doc_id` berbentuk:

```
subs:<package>:<item-utama>
```

Isi `inapp_purchase_data` adalah JSON. Setelah tahap 2:

```json
{
  "orderId": "SOP.3307-8958-2855-94796",
  "packageName": "com.google.android.apps.subscriptions.red",
  "productIds": ["g1.30gb", "g1.ai.pro"],
  "purchaseState": 0,
  "autoRenewing": true,
  "purchaseToken": "bjdhphjp..."
}
```

Yang berubah tiap tahap: `orderId`, `purchaseToken`, dan `doc_id`. `productIds`
mengikuti isi item set.

Catatan pembaca: sebagian versi Play menulis field tunggal `productId`
(contoh: `"g1.30gb.1month_eft"`) dengan `doc_id` mengandung suffix offer. Pembaca di
`scripts/dump_sub.py` menerima kedua bentuk.

---

## 5. `responseCode`

Nilai dikembalikan oleh `launchBillingFlow` dan lewat
`ProxyBillingActivity ... resultCode N and billing's responseCode: N` di logcat.

| Kode | Nama | Penyebab nyata |
|---|---|---|
| 0 | `OK` | berhasil |
| 1 | `USER_CANCELED` | kasir ditutup |
| 2 | `SERVICE_UNAVAILABLE` | jaringan |
| **3** | **`BILLING_UNAVAILABLE`** | **negara Play ≠ negara perangkat/pembayaran** |
| 4 | `ITEM_UNAVAILABLE` | SKU tidak ada di negara akun |
| 5 | `DEVELOPER_ERROR` | parameter replacement cacat |
| 6 | `ERROR` | langganan menolak plan change |

Kalau muncul dialog tanpa `responseCode` sama sekali:

> *"Kami tidak dapat mengubah paket langganan Anda. Kelola langganan"*

itu penolakan di UI builder Play, sebelum billing dipanggil. Periksa `replaceFrom` dan
apakah item itu benar-benar ada di langganan.

---

## 6. Cara Frida masuk

1. `frida-server` dijalankan di perangkat, port 27042, lalu di-`adb forward`.
2. Sesi menempel ke proses `com.google.android.apps.subscriptions.red` (app Google One).
3. `FRIDA_JS` membuat `DexClassLoader` ke `/data/local/tmp/module_910.apk` dan memuat
   `BillingClient` 9.1.0 dari situ — **tanpa** mengganti app-nya.
4. `queryProductDetailsAsync` mengambil offer token asli dari Play.
5. `launchBillingFlow` dipanggil dari main thread app, sehingga `ProxyBillingActivity`
   muncul persis seperti checkout normal.

Konsekuensi: proses Google One **harus hidup** selama checkout. Kalau host melepas sesi
dan app mati, `ProxyBillingActivity` ikut mati dengan pesan:

```
W/ActivityTaskManager: Force removing ActivityRecord ...: app died, no saved state
```

Karena itu skrip tahap menahan sesi (`HOLD_SECONDS`) selama kasir dibuka.

---

## 7. Yang tidak dilakukan repo ini

- Tidak mengubah APK Play atau Google One.
- Tidak memalsukan harga, SKU, atau negara di sisi server.
- Tidak menyentuh pembayaran: uang berpindah hanya lewat kasir Play asli dengan metode
  bayar milik akun.
