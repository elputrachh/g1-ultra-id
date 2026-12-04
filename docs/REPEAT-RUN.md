# Run ulang — akun baru

Checklist ini untuk mengulang seluruh rantai di **akun Google baru**, tanpa
menyentuh akun yang sudah punya Ultra.

Perkiraan waktu: 40–60 menit di luar waktu pembuatan akun.
Modal: **Rp 51.615** (langganan) + cadangan hold otorisasi ± Rp 16.000 → siapkan **Rp 70.000**.

---

## 0. Yang harus disiapkan sebelum menyentuh apa pun

| # | Syarat | Kenapa |
|---|---|---|
| 1 | Akun Google**baru**, belum pernah punya langganan Google One aktif | Akun dengan sub aktif ditolak di tahap 2 |
| 2 | Metode bayar **Indonesia**, atas nama sendiri | Profil pembayaran luar negeri → `responseCode 3` |
| 3 | Saldo cukup **Rp 70.000** (termasuk hold) | Hold ditempel sebelum transaksi, gagal kalau pas-pasan |
| 4 | Nomor HP untuk verifikasi akun | Google minta telepon/SMS saat akun baru |
| 5 | Metode bayar **berbeda** dari akun lama | Satu kartu di banyak akun = pola yang gampang ditandai |

> Metode bayar e-wallet (GoPay/DANA) boleh, tapi harus punya **cadangan kartu**.
> Di run pertama, checkout baru lolos setelah kartu dipasang sebagai cadangan.

---

## 1. Perangkat jadi Indonesia — sebelum akun dipasang

Urutannya tidak boleh dibalik. Play menulis cache negara akun **pada saat akun
ditambahkan**; memperbaikinya setelah itu butuh lepas-pasang.

```bash
python scripts/prep_id.py
```

Lalu reboot, lalu jalankan sekali lagi (prop `gsm.*` hilang tiap boot):

```bash
adb reboot
# tunggu boot
python scripts/prep_id.py
```

### Gerbang 1 — jangan lanjut kalau salah satu meleset

```bash
adb shell getprop gsm.sim.operator.iso-country      # harus: id
adb shell getprop gsm.operator.numeric              # harus: 51010
```

```bash
adb shell su -c "sqlite3 /data/data/com.google.android.gsf/databases/gservices.db \
  \"select value from main where name='device_country';\""
# harus: id
```

Ketiganya `id`? Lanjut. Ada yang bukan? **Berhenti**, ulangi `prep_id.py`.

---

## 2. Lepas akun lama, pasang akun baru

Akun lama tetap aktif di sisi Google — yang dilepas hanya login di perangkat ini.

1. Play → foto profil → **Kelola akun** → hapus akun yang ada di perangkat.
2. Tambahkan akun Google baru.
3. Buka Play, tunggu sampai halaman depan tampil normal.

### Gerbang 2 — verifikasi negara akun baru

```bash
adb shell su -c "grep -oE 'account-play-country[^<]*<[^<]*' \
  /data/data/com.android.vending/shared_prefs/finsky.xml"
```

Yang benar:

```
account-play-country<email-baru>">ID
```

Kalau tertulis selain `ID`: **berhenti**. Hapus akun, ulangi bagian 1, pasang lagi.
Jangan coba checkout — hasilnya `responseCode 3` dan tidak mengubah apa pun.

---

## 3. Tambah metode bayar

Play → Pembayaran & langganan → Metode pembayaran → **Tambahkan metode bayar**.

- Isi **alamat Indonesia** yang valid. Ini yang menentukan negara profil pembayaran.
- Nama pemegang sesuai kartu/rekening. Jangan `test test`.
- Setelah metode utama masuk, tambahkan **kartu sebagai cadangan**.
- Aktifkan cadangan (Play akan minta konfirmasi terpisah).

> Hold otorisasi ± Rp 16.000 ikut ditempel saat verifikasi metode. Pastikan saldo
> tidak tipis — kalau hold gagal, metodenya ditolak walau saldo cukup untuk
> pembelian sebenarnya.

---

## 4. Tahap 1 — bentuk langganan dua item

Dari toolkit upstream:

```bash
python plan_a_menu.py      # pilih 3 (initial)
```

Kasir harus menampilkan **dua** item:

```
30 GB + Gmail Professional Add On
Rp 46.500/month + pajak
  30 GB                      Rp 14.500
  Gmail Professional Add On  Rp 32.000
```

### Gerbang 3 — jangan bayar kalau bukan dua item

Kalau kasir hanya menampilkan satu item, **tutup kasir**. Langganan satu item tidak
bisa dipakai di tahap 2 — `replaceFrom` akan ditolak karena add-on tidak ada.

Setelah bayar, tunggu 15–30 detik, lalu:

```bash
python scripts/dump_sub.py
```

Harus muncul `productIds: ["g1.30gb", "g1.workspace_addon"]`.

---

## 5. Tahap 2 — add-on jadi Ultra

Pastikan app Google One **terbuka dan di depan** sebelum menjalankan skrip. Kalau
tidak, `launchBillingFlow` gagal tanpa pesan.

```bash
python scripts/stage2_ultra.py 900
```

Kasir: `30 GB + Google AI Ultra (30 TB)`, mulai siklus berikutnya, **tanpa** baris
tagihan hari ini. Ada baris "Anda menghapus Gmail Professional Add On".

### Gerbang 4 — titik refund

Kalau yang muncul:

> *Kami tidak dapat mengubah paket langganan Anda. Kelola langganan*

…maka tahap 2 gagal dan **tidak ada jalan lanjut** di akun itu. Rp 51.615 tahap 1
sudah terpotong dan tidak bisa ditarik. Di sinilah kamu refund jasa, bukan
langganan.

---

## 6. Tahap 3 — lepas 30 GB

```bash
python scripts/stage3_strip.py 900
```

Kasir: `Google AI Ultra (30 TB)`, mulai siklus berikutnya, "Anda menghapus 30 GB".

Verifikasi:

```bash
python scripts/dump_sub.py
```

Yang benar — perhatikan `doc_id`, bukan `productIds`:

```
=== subs:com.google.android.apps.subscriptions.red:g1.ai.pro ===
  products     : g1.ai.pro,g1.30gb
  autoRenewing : True
```

`g1.30gb` **masih ada** di `productIds`. Itu normal — Play mencabutnya pada tanggal
siklus berikutnya, bukan sekarang. Yang menandakan berhasil adalah suffix `doc_id`
pindah ke `g1.ai.pro`.

---

## 7. Verifikasi akhir — tiga tempat

| Tempat | Yang harus terbaca |
|---|---|
| Play → Langganan | `Aktif` · `Google AI Ultra (30 TB) + 30 GB` |
| Play → Kelola langganan | `30 GB — Berakhir pada <tanggal siklus>` · `Google AI Ultra (30 TB)` |
| App Google One | `Paket saat ini: Google AI Ultra` + tombol `Kelola` |

Kalau app Google One masih `Lite (30 GB)` + `Upgrade`, itu **cache**. `am force-stop`,
buka lagi. Play yang pegang kebenaran.

Kalau Antigravity/Gemini masih free tier: logout lalu login ulang. Entitlement
di-cache per sesi.

---

## 8. Sebelum menutup pekerjaan

- [ ] Catat `orderId` dan tanggal siklus berikutnya.
- [ ] Kirim ke klien: tanggal tagihan penuh, dan cara membatalkan.
- [ ] Batalkan langganan **akun lama** kalau tidak mau bayar dua Ultra.
- [ ] `am force-stop` app, cabut sesi Frida, tutup skrip tahap.
- [ ] Kalau ini pekerjaan berbayar: screenshot chat sebagai testimoni (dengan izin).

---

## Tabel kegagalan

| Gejala | Sebab | Tindakan |
|---|---|---|
| `responseCode 3` | negara tidak cocok | ulangi bagian 1, lepas-pasang akun |
| "Kami tidak dapat mengubah paket" | `replaceFrom` tidak ada di langganan | akun tidak eligible — refund jasa |
| Kasir tidak muncul | app Google One tidak di depan | buka app, tunggu, ulangi |
| `app died, no saved state` | sesi Frida dilepas saat checkout | jalankan ulang, jangan tutup skrip |
| Metode bayar ditolak | saldo tidak cukup untuk hold | isi minimal Rp 70.000 |
| `g1.30gb` masih di `productIds` | normal sampai tanggal siklus | bukan masalah |

Detail tiap kegagalan: [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md).
