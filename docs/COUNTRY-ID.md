# Menyelaraskan negara ke Indonesia

Bagian ini yang tidak ada di repo upstream, dan bagian inilah yang menghabiskan
sebagian besar waktu. Parameter billing-nya benar sejak awal; yang menolak adalah **negara**.

---

## Gejalanya

Setiap checkout — jalur eksploit maupun pembelian biasa — berakhir sama:

```
W/ProxyBillingActivity: Activity finished with resultCode 3
                        and billing's responseCode: 3
```

`3` = `BILLING_UNAVAILABLE`. Di layar:

> **Terjadi error**
> Pembelian Anda tidak dapat diselesaikan. Perbarui setelan akun Play Anda agar
> negara Play yang dipilih sesuai dengan negara tempat tinggal Anda.

Tidak ada langganan yang pernah terbentuk (`subs:` rows = 0).

---

## Empat lapis yang harus sepakat

| # | Lapis | Letak | Nilai target |
|---|---|---|---|
| 1 | SIM / operator | `getprop gsm.*` | `id`, `51010`, `Telkomsel` |
| 2 | GMS device country | `gservices.db` → `main.device_country` | `id` |
| 3 | Play account country | `shared_prefs/finsky.xml` → `account-play-country<email>` | `ID` |
| 4 | Payments profile + IP | Google Payments, jaringan keluar | Indonesia |

MuMu Player 12 keluar dari kotak sebagai **FarEasTone, MCC 302** (Taiwan). Dari situ GMS
menurunkan `device_country=ca`. Play lalu mengunci negara akun ke `CA` saat akun
dipasang — dan mengubah prop setelahnya **tidak** memperbaiki cache itu.

---

## Urutan yang benar

Urutannya bukan selera. Kalau dibalik, hasilnya cache negara yang keracunan dan harus
diulang dari nol.

```
1. boot perangkat
2. set prop gsm.*          ← sumber kebenaran untuk GMS
3. stop GMS / Play / GSF
4. tulis device_country    ← database, bukan prop
5. balikin ownership db
6. pm clear Play
7. reboot
8. LEPAS akun Google, PASANG ulang   ← cache negara ditulis di sini
9. verifikasi 3 lapis
10. baru buka checkout
```

Langkah 8 adalah yang paling sering dilewat. **Play menulis `account-play-country`
pada saat akun ditambahkan.** Kalau akun sudah terpasang sebelum langkah 2–7, hapus dan
pasang ulang.

---

## Perintah

### 1. Prop SIM

```bash
adb shell su -c 'setprop gsm.sim.operator.iso-country id'
adb shell su -c 'setprop gsm.operator.iso-country id'
adb shell su -c 'setprop gsm.sim.operator.numeric 51010'
adb shell su -c 'setprop gsm.operator.numeric 51010'
adb shell su -c 'setprop gsm.sim.operator.alpha Telkomsel'
adb shell su -c 'setprop gsm.operator.alpha Telkomsel'
```

Cek:

```bash
adb shell getprop gsm.sim.operator.iso-country   # id
adb shell getprop gsm.operator.numeric           # 51010
```

Catatan: `setprop gsm.*` **kembali ke nilai lama setelah reboot**. Simpan skripnya,
jalankan lagi setiap boot. `MuMuManager setting` hanya mendukung `android_id`,
`mac_address`, dan `imei` — tidak ada opsi operator.

### 2. `device_country`

```bash
adb shell su -c 'am force-stop com.android.vending'
adb shell su -c 'am force-stop com.google.android.gms'
adb shell su -c 'am force-stop com.google.android.gsf'

adb shell su -c 'chmod 660 /data/data/com.google.android.gsf/databases/gservices.db'
adb shell su -c "sqlite3 /data/data/com.google.android.gsf/databases/gservices.db \
  \"update main set value='id' where name='device_country';\""

# kalau barisnya belum ada
adb shell su -c "sqlite3 /data/data/com.google.android.gsf/databases/gservices.db \
  \"insert into main(name,value) values('device_country','id');\""

# WAJIB: kembalikan ke GMS, kalau tidak GMS tidak bisa membuka databasenya
adb shell su -c 'chown u0_a12:u0_a12 /data/data/com.google.android.gsf/databases/gservices.db'
adb shell su -c 'chmod 660 /data/data/com.google.android.gsf/databases/gservices.db'
```

Semua ini dibungkus di [`scripts/prep_id.py`](../scripts/prep_id.py).

### 3. Bersihkan cache negara Play

```bash
adb shell pm clear com.android.vending
adb reboot
```

Setelah `pm clear`, Play **sering mati saat dibuka** (`start timeout` di logcat):

```
I/Zygote: fakeProductInfoIfNeed callded! com.android.vending
W/ActivityManager: Process ... com.android.vending failed to attach
I/ActivityManager: Killing ... : start timeout
```

Itu normal. Reboot menyelesaikannya. Kalau setelah reboot masih mati, ulangi
`pm clear` sekali lagi lalu reboot.

### 4. Pasang ulang akun

Play → profil → **Kelola akun** → hapus akun Google dari perangkat, lalu tambahkan lagi.
Langkah ini yang menulis ulang `account-play-country`.

### 5. Verifikasi

```bash
# tiga lapis, harus kompak
adb shell su -c "sqlite3 /data/data/com.google.android.gsf/databases/gservices.db \
  \"select value from main where name='device_country';\""
adb shell getprop gsm.sim.operator.iso-country
adb shell su -c "grep -oE 'account-play-country[^<]*<[^<]*' \
  /data/data/com.android.vending/shared_prefs/finsky.xml"
```

Keluaran yang benar:

```
device_country = id
sim iso        = id
play country   = account-play-countryarchangelptr@gmail.com">ID</string>
```

`scripts/prep_id.py` mencetak ketiganya di akhir.

### 6. Metode bayar dan IP

- Payments profile harus Indonesia: Play → Pembayaran & langganan → Metode pembayaran →
  setelan → negara. Profil ID Indonesia berbentuk `XXXX-XXXX-XXXX`.
- Kartu debit/kredit Indonesia. Kalau kartu luar negeri, Play bisa menolak walau negara
  akun sudah benar.
- IP keluar Indonesia. Kalau memakai proxy, **whitelist** domain Google — banyak proxy
  residensial memblokir `*.google.com` lewat jalurnya, dan checkout akan gagal dengan
  error jaringan, bukan error negara.

---

## Yang terbukti memperbaiki, dan yang tidak

| Tindakan | Hasil |
|---|---|
| Ubah prop `gsm.*` saja | tidak cukup, GMS menurunkan ulang tiap boot |
| Ubah `device_country` saja | tidak cukup, akun sudah terlanjur di-cache |
| `pm clear` Play tanpa pasang ulang akun | tidak cukup |
| Prop + database + **akun dipasang ulang** | checkout jalan |
| Akun baru dibuat saat perangkat sudah Indonesia | paling bersih, tanpa sisa cache |

Kalau satu akun sudah beberapa kali mencoba, kuota promo `eft-*` bisa hangus. Checkout
tetap bisa, tapi tanpa harga percobaan — muncul:

> *"Anda masih dapat berlangganan meskipun tidak memenuhi syarat untuk uji coba gratis."*

Untuk jalur eksploit ini promo tidak dipakai; yang penting langganan dua item terbentuk.

---

## Kalau masih `responseCode 3`

Periksa berurutan, jangan lompat:

1. `device_country` benar-benar `id` **setelah** reboot?
2. `gsm.sim.operator.iso-country` masih `id`? (sering hilang setelah reboot)
3. Akun sudah dilepas dan dipasang ulang **setelah** langkah 1–2?
4. `account-play-country` di `finsky.xml` sudah `ID`?
5. Payments profile negara Indonesia?
6. IP keluar Indonesia dan tidak diblokir proxy?
7. Play versi terbaru (auto-update) — versi lama tidak punya UI builder untuk item
   replacement.

Kalau semuanya hijau tapi tetap `3`, jalur yang paling cepat adalah **akun Google baru**
yang dibuat setelah perangkat dan IP sudah Indonesia.
