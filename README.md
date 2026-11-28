# 💰 Aplikasi Pencatatan Dana Pinjam (Hutang & Piutang Pribadi)

Aplikasi pencatatan dana pinjaman (piutang & hutang pribadi) modern, interaktif, responsif, dan siap online 24 jam berbasis **Python**, **Streamlit**, dan database cloud **PostgreSQL Supabase**.

Dapat diakses secara bersamaan dari **Laptop, HP (Smartphone), dan Tablet** dari mana saja dengan sinkronisasi data instan secara real-time.

---

## 🌟 Fitur Utama

- 🌐 **Online 24 Jam Nonstop:** Siap dideploy ke **Streamlit Community Cloud** (gratis).
- ☁️ **Database Cloud PostgreSQL (Supabase):** Menggunakan `psycopg2-binary` dengan skema otomatis (`SERIAL PRIMARY KEY`).
- 🔒 **Aman & Terisolasi:** Kredensial sensitif disimpan di `st.secrets["DATABASE_URL"]` dan dikecualikan oleh `.gitignore`.
- 📱 **Tampilan Responsif Mobile & Desktop:** Tampilan optimal di layar ponsel maupun monitor laptop.
- 📊 **Dashboard & KPI Otomatis:** Menghitung total piutang aktif, hutang aktif, dana kembali, dan hutang terbayar.
- 🔔 **Peringatan Jatuh Tempo & WhatsApp:** Deteksi otomatis transaksi lewat jatuh tempo (*overdue*) dan mendekati jatuh tempo dengan tombol kirim pesan pengingat WhatsApp 1-klik.
- 💳 **Pencatatan Cicilan & Pelunasan:** Otomatis mengubah status menjadi *Lunas* saat sisa tagihan = Rp 0.
- 📥 **Export Data:** Unduh laporan ke format Excel (`.xlsx`) dan CSV (`.csv`).

---

## 🚀 Panduan Online 24 Jam ke Streamlit Community Cloud

### Langkah 1: Buat Database PostgreSQL di Supabase (Gratis)
1. Buka [https://supabase.com](https://supabase.com) dan buat akun (gratis).
2. Klik **"New Project"**, isi nama project (misalnya: `catatan-dana-pinjam`), dan tentukan **Database Password** (catat password ini).
3. Setelah project siap, buka menu **Project Settings** (ikon gear di kiri bawah) ➔ **Database**.
4. Gulir ke bagian **Connection String**, pilih tab **URI** (mode Session Pooler port 6543 atau Direct port 5432).
5. Salin URL tersebut, contohnya:
   ```
   postgresql://postgres.[PROJECT-REF]:[YOUR-PASSWORD]@aws-0-[REGION].pooler.supabase.com:6543/postgres
   ```
   *(Ganti `[YOUR-PASSWORD]` dengan password database yang Anda buat tadi)*.

---

### Langkah 2: Uji Coba di Laptop (Lokal) dengan Secrets
1. Buat file baru di dalam folder `.streamlit/` dengan nama `secrets.toml`:
   ```powershell
   notepad .streamlit\secrets.toml
   ```
2. Tempelkan baris URL Supabase Anda:
   ```toml
   DATABASE_URL = "postgresql://postgres.[PROJECT-REF]:[PASSWORD]@aws-0-[REGION].pooler.supabase.com:6543/postgres"
   ```
3. Simpan dan jalankan aplikasi dengan mengklik **`run.bat`** (atau via terminal: `streamlit run app.py`).
4. Pada sidebar aplikasi akan muncul status:
   `🌐 Mode: PostgreSQL ☁️ (Supabase)`
   Semua tabel (`transaksi_pinjaman` & `riwayat_pembayaran`) otomatis dibuat di Supabase!

> *Catatan: File `.streamlit/secrets.toml` sudah dimasukkan ke `.gitignore` sehingga password Anda tidak akan terunggah ke GitHub.*

---

### Langkah 3: Unggah Proyek ke GitHub
Buka terminal / PowerShell di folder proyek ini:

```powershell
# 1. Tambahkan semua file proyek
git add .

# 2. Buat commit pertama
git commit -m "Aplikasi Catatan Dana Pinjam siap online dengan PostgreSQL Supabase"

# 3. Ubah nama branch utama menjadi main
git branch -M main

# 4. Hubungkan ke repositori GitHub Anda (buat repo baru di github.com)
git remote add origin https://github.com/USERNAME-ANDA/catatan-dana-pinjam.git

# 5. Push ke GitHub
git push -u origin main
```

---

### Langkah 4: Deploy di Streamlit Community Cloud
1. Kunjungi [https://share.streamlit.io](https://share.streamlit.io) dan login dengan akun GitHub Anda.
2. Klik tombol **"Create app"** / **"New app"**.
3. Pilih repositori: `USERNAME-ANDA/catatan-dana-pinjam`.
4. Branch: `main`.
5. Main file path: `app.py`.
6. Klik **"Advanced settings..."** ➔ buka tab **Secrets**.
7. Tempel konfigurasi database Anda di kolom Secrets:
   ```toml
   DATABASE_URL = "postgresql://postgres.[PROJECT-REF]:[PASSWORD]@aws-0-[REGION].pooler.supabase.com:6543/postgres"
   ```
8. Klik **"Save"**, lalu klik **"Deploy!"**.
9. Selesai! Dalam 1-2 menit aplikasi Anda akan live online di internet dengan URL seperti:
   👉 `https://catatan-dana-pinjam.streamlit.app`

Sekarang Anda bisa mengakses, mencatat, dan memantau hutang/piutang dari HP atau laptop kapan saja dan di mana saja 24 jam nonstop!
