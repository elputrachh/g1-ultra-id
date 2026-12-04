# Troubleshooting lapangan

Semua entri di sini benar-benar terjadi selama satu sesi riset, bukan daftar teori.
Formatnya: gejala → sebab → tindakan.

---

## Billing

### `responseCode 3` di setiap checkout

**Gejala.** Kasir terbuka, nominal benar, tekan bayar → dialog
*"Pembelian Anda tidak dapat diselesaikan…"*. Logcat:
`resultCode 3 and billing's responseCode: 3`.

**Sebab.** Negara Play tidak cocok. Lihat [`COUNTRY-ID.md`](COUNTRY-ID.md).

**Tindakan.** Selaraskan empat lapis negara, lalu **pasang ulang akun**.
`pm clear` saja tidak cukup.

---

### "Kami tidak dapat mengubah paket langganan Anda"

**Gejala.** Kasir terbuka lalu langsung tertutup. Dialog di atas app Google One:

![Tidak dapat mengubah paket](img/06-cannot-change-plan.jpg)

`Kami tidak dapat mengubah paket langganan Anda. Kelola langganan`

**Sebab A.** `replaceFrom` menunjuk item yang tidak ada di langganan.
Contoh nyata: langganan hanya berisi `g1.30gb`, lalu diminta
`replaceFrom: "g1.workspace_addon"`.

**Sebab B.** Mencoba mengganti base item (`replaceFrom: "g1.30gb"`). Base item tidak
bisa di-replace — dia yang menentukan tier.

**Tindakan.** Pastikan `g1.30gb` dan `g1.workspace_addon` dibeli dalam **satu** transaksi
(tahap 1), baru tahap 2 mengganti add-on.

---

### Tahap 2/3 tidak membuka kasir sama sekali

**Gejala.** Log berhenti di `params_built`, tidak ada `launched`. Activity teratas
balik ke launcher.

**Sebab.** `launchBillingFlow` dipanggil saat app Google One tidak punya activity di
depan (proses baru restart, atau app lain yang jadi foreground).

**Tindakan.** Buka Google One dulu, tunggu sampai layar utamanya tampil, baru jalankan
skrip tahap. Kalau masih gagal, `am force-stop`, buka lagi, tunggu 20 detik, ulangi.

---

### `ProxyBillingActivity ... app died, no saved state`

**Sebab.** Host melepas sesi Frida dan proses Google One ikut mati saat checkout
berjalan.

**Tindakan.** Skrip tahap menahan sesi (`HOLD_SECONDS`). Jangan tutup jendela skrip
sebelum kasir selesai. Kalau mau keluar lebih cepat, selesaikan atau tutup kasirnya dulu.

---

### `Plan A 需要 Billing 9.1.0 Item 级替换 API`

**Sebab.** `module_910.apk` tidak ada di `/data/local/tmp/`, atau gagal di-load
`DexClassLoader`.

**Tindakan.**

```bash
adb shell ls -l /data/local/tmp/module_910.apk
adb push modules/module_910.apk /data/local/tmp/module_910.apk
```

Ukuran file harus ±187 KB. Salinan 0 byte atau terpotong = push ulang.

---

## Perangkat dan Play

### Play mati saat dibuka setelah `pm clear`

**Gejala.** Logcat: `failed to attach` lalu `Killing ... : start timeout`. Layar kosong.

**Sebab.** Registrasi GMS/GSF belum pulih setelah data Play dihapus.

**Tindakan.** Reboot. Kalau masih mati, `pm clear com.android.vending` sekali lagi lalu
reboot.

---

### `uiautomator dump` → `null root node`

**Sebab.** Window aman (prompt sandi Play) menolak akses accessibility.

**Tindakan.** Tidak ada. Pakai screenshot + koordinat. Prompt sandi memang tidak bisa
di-dump.

---

### Screenshot hitam / file 0 byte

**Sebab A.** Hardware overlay SurfaceFlinger dimatikan
(`service call SurfaceFlinger 1008 i32 1`), sehingga `screencap` mengembalikan frame
kosong walau jendela di host tampil normal.

**Tindakan.** Nyalakan lagi:

```bash
adb shell service call SurfaceFlinger 1008 i32 0
```

**Sebab B.** Window aman (sandi) memblokir capture.

**Tindakan.** Tidak ada. Minta operator mengetik sandi langsung.

---

### `adb exec-out screencap -p > file` menghasilkan PNG rusak

**Sebab.** PowerShell mengubah byte di pipeline (CRLF translation).

**Tindakan.** Dua langkah:

```bash
adb shell screencap -p /sdcard/x.png
adb pull /sdcard/x.png .
```

---

### Prop `gsm.*` kembali ke Taiwan setelah reboot

**Sebab.** `setprop` tidak persisten, dan MuMu hanya bisa menyetel `android_id`,
`mac_address`, `imei` lewat antarmuka `simulation`.

**Tindakan.** Jalankan ulang `scripts/prep_id.py` setiap boot, sebelum membuka Play.

---

## Verifikasi data

### `library.db` bilang 0 langganan padahal Ultra aktif

**Sebab.** Sebagian versi Play menulis `"productId": "g1.30gb.1month_eft"` (tunggal)
bukan `"productIds": [...]`. Pembaca yang hanya melihat `productIds` akan melewatkannya.

**Tindakan.** Pakai `scripts/dump_sub.py` yang menerima kedua bentuk dan tetap menampilkan
JSON mentah.

---

### `subs:` kosong padahal pembayaran sukses

**Sebab.** Play menulis `library.db` dengan jeda beberapa detik setelah pembayaran.

**Tindakan.** Tunggu 15–30 detik, tarik ulang database. Kalau tetap kosong, cek
`Play → Langganan` — kalau di sana juga kosong, pembayarannya memang gagal.

---

## Entitlement

### Ultra aktif di Play tapi Antigravity/Gemini masih free tier

**Sebab A.** Tahap 3 belum dijalankan. Dengan item set `{g1.30gb, g1.ai.pro}`,
Google One membaca paketnya sebagai `Lite + add-on`, bukan Ultra.

**Sebab B.** Entitlement di-cache per sesi login.

**Tindakan.**

1. Selesaikan tahap 3 sampai `library.db` hanya berisi `g1.ai.pro`
   dan app Google One menampilkan `Google AI Ultra`.
2. Logout lalu login ulang di aplikasi yang bersangkutan.
3. Kalau masih free tier, tunggu 15–60 menit — propagasi entitlement di sisi Google
   tidak instan.

---

### App Google One menampilkan paket lama / "Unable to load"

**Sebab.** Cache lokal app belum disusul oleh backend, dan kartu Storage/Clean up butuh
jaringan yang sehat.

**Tindakan.** `am force-stop`, buka lagi. Kalau masih, buka
`Play → Langganan` — halaman itu membaca server dan selalu paling akurat.

---

## Lingkungan kerja

### Beberapa skrip tahap berebut frida-server

**Gejala.** `frida-server` mati-hidup, dua proses menulis log yang sama.

**Tindakan.** Sebelum menjalankan tahap baru:

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
  Where-Object { $_.CommandLine -match "stage|add_addon|drive_stage|ultra_direct" } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

---

### `Tee-Object` gagal dengan "file is being used by another process"

**Sebab.** Dua proses menulis file log yang sama.

**Tindakan.** Pakai redirect biasa, satu proses per file:

```powershell
python stage2_ultra.py 900 > log-stage2.txt 2>&1
```

---

### Nama file CJK rusak / perintah `su -c` pecah di PowerShell 5.1

**Sebab.** PowerShell 5.1 menulis UTF-8 tanpa BOM secara salah dan memakan tanda kutip
bersarang.

**Tindakan.** Jangan menaruh perintah `su -c` panjang di satu baris PowerShell. Tulis
skrip `.py` dan jalankan itu.
