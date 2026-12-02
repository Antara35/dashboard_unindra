# PROMPT EKSEKUSI: Web Analisis Sentimen Ulasan Google Maps UNINDRA

> Cara pakai: buat folder proyek kosong, masukkan folder `referensi/` berisi dataset CSV, notebook/kode Python model, kamus normalisasi (kalau ada), dan 2 screenshot desain (dashboard Looker Studio dan halaman Data Training). Jalankan Claude Code di folder itu, lalu tempel seluruh isi di bawah garis ini.

---

## PERAN

Kamu adalah software engineer senior sekaligus data scientist. Bangun aplikasi web lengkap untuk tugas akhir S1 Teknik Informatika (Universitas Indraprasta PGRI) sesuai spesifikasi di bawah. Kerjakan bertahap, jalankan dan uji sendiri setiap tahap, dan jangan mengarang data atau angka.

## KONTEKS

- Judul: **Analisis Sentimen Ulasan Kampus Universitas Indraprasta PGRI pada Google Maps Menggunakan Metode TF-IDF dan Support Vector Machine.**
- Data: ulasan Google Maps UNINDRA Kampus A dan Kampus B, 2.142 ulasan berlabel tiga kelas (positif, netral, negatif). Label berasal dari LLM Llama 3-70B.
- Model dari paper (wajib direproduksi):
  - Preprocessing: cleaning, case folding, tokenization, normalisasi (kamus), stopword removal, stemming (Sastrawi).
  - TF-IDF: `TfidfVectorizer(min_df=1, max_df=0.9, max_features=3000)`.
  - SVM: kernel `linear`, `class_weight='balanced'`.
  - Evaluasi: confusion matrix, accuracy, precision, recall, F1-score, dan 10-fold cross validation.
  - Hasil acuan paper: accuracy **85,08%**, macro precision **74,73%**, macro recall **78,21%**, macro F1 **75,80%**; rata-rata 10-fold accuracy **85,76%**.
- Aplikasi dijalankan lokal (Laragon, MySQL), cukup untuk demo sidang.

## TEKNOLOGI (wajib)

- Backend: **Flask** (Python 3.10+), SQLAlchemy atau mysql-connector, Flask-Login.
- Database: **MySQL**.
- Frontend: Jinja2 + **Bootstrap 5** + **Chart.js** (tanpa framework JS berat).
- ML: scikit-learn, pandas, Sastrawi, joblib, `wordcloud`, matplotlib.
- Laporan PDF: ReportLab atau WeasyPrint.
- Semua teks antarmuka dalam bahasa Indonesia.

## TAHAP 0 – INSPEKSI (jangan menulis kode aplikasi dulu)

1. Baca isi folder `referensi/`: dataset, notebook, kamus, dan screenshot.
2. Laporkan: nama kolom dataset, jumlah baris, distribusi label per kampus, format tanggal, dan kolom rating.
3. Jika kode Python model atau kamus normalisasi tidak ada, katakan dengan jelas, lalu susun ulang pipeline dari spesifikasi di atas dan catat bahwa hasil bisa sedikit berbeda dari paper.
4. Ajukan pertanyaan jika ada yang ambigu, lalu lanjut.

## TAHAP 1 – REPRODUKSI MODEL

1. Buat modul `ml/` berisi `preprocessing.py`, `train.py`, `evaluate.py` yang menjalankan pipeline persis seperti paper.
2. Hitung evaluasi pada data uji dan 10-fold cross validation, lalu bandingkan dengan angka acuan paper. Tampilkan tabel perbandingan dan jelaskan selisihnya.
3. Gunakan `random_state=42` agar hasil dapat diulang.
4. Simpan fungsi `run_pipeline(df, test_size=0.2, seed=42)` yang mengembalikan: split data, model, vectorizer, prediksi, metrik, confusion matrix, dan bobot TF-IDF teratas.

## TAHAP 2 – KERANGKA APLIKASI

Struktur folder:

```
app/
  __init__.py
  config.py
  models.py
  routes/ (auth.py, dashboard.py, reviews.py, klasifikasi.py, laporan.py)
  services/ (preprocessing.py, pipeline.py, wordcloud_gen.py, report_pdf.py)
  templates/ (base.html, login.html, dashboard.html, reviews.html,
              data_training.html, data_testing.html, proses.html, hasil.html)
  static/ (css, js, img, wordcloud/)
ml/
sql/schema.sql
requirements.txt
.env.example
README.md
run.py
```

- Seed otomatis satu akun admin (username dan password dibaca dari `.env`).
- Kata sandi disimpan dengan hash (`werkzeug.security`).
- Semua halaman kecuali login membutuhkan autentikasi.

**Skema database** (buat di `sql/schema.sql` dan lewat migrasi/`create_all`):

| Tabel | Kolom utama |
|---|---|
| users | id, username, password_hash, nama, created_at |
| reviews | id, nama, kampus, rating, tanggal, ulasan_asli, ulasan_bersih, label |
| klasifikasi_run | id, waktu, rasio_train, parameter_tfidf, accuracy, macro_precision, macro_recall, macro_f1, cv_accuracy, status |
| dataset_split | id, run_id, review_id, subset (train/test) |
| hasil_prediksi | id, run_id, review_id, label_aktual, label_prediksi |
| evaluasi_kelas | id, run_id, kelas, precision, recall, f1, support |

## TAHAP 3 – TAMPILAN DAN FITUR

### Layout umum
- Sidebar kiri tetap, logo UNINDRA di atas, lalu menu berurutan:
  1. **Dashboard**
  2. **Data Ulasan**
  3. **Klasifikasi** (submenu: Data Training, Data Testing, Proses Klasifikasi, Hasil Klasifikasi)
  4. **Laporan**
- Topbar: tombol toggle sidebar dan nama admin (dropdown logout).
- Gaya mengikuti screenshot referensi: kartu putih, sudut membulat, warna biru dominan, badge berwarna untuk label (hijau = positif, abu/kuning = netral, merah = negatif), tabel bersih dengan paginasi.

### Dashboard (ikuti screenshot Looker Studio)
- Judul: "Dashboard Analisis Sentimen Ulasan Pengguna Google Maps Universitas Indraprasta PGRI".
- Filter: rentang tanggal, sentimen, bintang, **kampus (Semua/A/B)**. Semua komponen mengikuti filter (AJAX atau reload).
- Kartu KPI: Total Review, Rata-rata Rating Bintang, Sentimen Positif, Sentimen Netral, Sentimen Negatif.
- Donut: Distribusi Sentimen dan Distribusi Rating Bintang.
- Garis: Tren Review dari Waktu ke Waktu.
- Batang: 20 Kata dengan Bobot TF-IDF Tertinggi.
- Word cloud: Sentimen Positif dan Sentimen Negatif (gambar PNG dibuat di server).
- Tabel Ulasan Negatif dan Tabel Ulasan Terbaru (kolom Nama, Ulasan, Tanggal; pencarian, urutan, paginasi).

### Data Ulasan
- Unggah CSV dengan validasi kolom, penolakan duplikat dan baris tanpa teks ulasan, ringkasan hasil impor.
- Tabel dengan pencarian, filter kampus dan label, paginasi.
- Hapus satu data dan hapus semua (dengan konfirmasi).

### Klasifikasi
- **Data Training**: kartu "Total Data Training", "Proporsi Terhadap Data Survei", ringkasan jumlah per kelas, rasio default 80:20, tombol **"Bagi Ulang Data (Acak)"** (stratified), tabel data latih.
- **Data Testing**: kartu dan tabel data uji dengan label aktual.
- **Proses Klasifikasi**: tombol **"Mulai Proses"**. Proses berjalan di background thread dengan progress bar dan daftar tahap: Preprocessing, TF-IDF, Pelatihan SVM, Pengujian, Evaluasi. Frontend polling status; setelah selesai **otomatis redirect ke Hasil Klasifikasi**.
- **Hasil Klasifikasi**: accuracy, precision, recall, F1 per kelas dan macro average, confusion matrix (heatmap), hasil 10-fold CV, tabel prediksi (label aktual vs prediksi dengan badge benar/salah).

### Laporan
- Tombol cetak/unduh PDF berisi: ringkasan data, distribusi sentimen, metrik evaluasi, confusion matrix, dan 20 kata TF-IDF teratas.

## TAHAP 4 – PENGUJIAN

1. Uji pipeline: tampilkan tabel perbandingan metrik aplikasi vs paper.
2. Uji fungsi aplikasi dengan skenario black box (login benar/salah, unggah CSV valid/invalid, bagi ulang data, mulai proses, redirect ke hasil, cetak laporan) dan tampilkan hasil dalam tabel (skenario, input, hasil yang diharapkan, status).
3. Perbaiki bug yang ditemukan sebelum melanjutkan.

## TAHAP 5 – DOKUMENTASI

- `README.md`: cara instal, konfigurasi `.env`, membuat database, menjalankan aplikasi di Laragon, dan akun admin awal.
- Buat folder `docs_bab4/` berisi bahan Bab IV: daftar use case dan skenario, alur activity untuk tiap use case utama (dalam format teks/Mermaid), flowchart pipeline, dan daftar screenshot yang harus diambil.

## ATURAN PENTING

- Jangan menulis ulang model ke bahasa lain; gunakan scikit-learn langsung di Flask.
- Jangan pakai data dummy kecuali untuk uji dan beri tanda jelas.
- Jangan hardcode kredensial; gunakan `.env`.
- Jalankan aplikasi dan semua pengujian sendiri sebelum melaporkan selesai.
- Setelah tiap tahap, beri ringkasan singkat: apa yang dibuat, apa yang diuji, dan hal yang perlu keputusan saya.
- Jika angka hasil berbeda dari paper, jelaskan penyebabnya dan jangan menyetel parameter supaya "cocok" tanpa memberi tahu saya.

## KRITERIA SELESAI

- Login berfungsi dan semua halaman terlindungi.
- Unggah CSV 2.142 data berhasil dan tampil di Data Ulasan.
- Tombol "Mulai Proses" menjalankan pipeline sampai selesai lalu pindah otomatis ke Hasil Klasifikasi.
- Dashboard menampilkan semua komponen dan filter berfungsi.
- Laporan PDF dapat diunduh.
- Metrik model dibandingkan dengan paper dan selisihnya dijelaskan.
- README dan `docs_bab4/` tersedia.

Mulai dari **Tahap 0** sekarang.
