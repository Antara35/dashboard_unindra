# PRD REVISI v2: Web Analisis Sentimen Ulasan Google Maps UNINDRA
*(Diperbarui: Revisi Spesifikasi Multi-Role & 4 Kartu Laporan PDF)*

> **Dokumen ini menggantikan PRD v1 dan bagian "Tahap 3" pada PROMPT_Eksekusi.** Jika ada pertentangan antara dokumen lama dan dokumen ini, **ikuti dokumen ini**. Hal yang tidak dibahas di sini tetap mengikuti PRD v1 dan prompt eksekusi (teknologi, spesifikasi model, desain dashboard, aturan umum).

---

## 1. Ringkasan Perubahan Spesifikasi

| Aspek | Spesifikasi Awal | Spesifikasi Revisi v2 (Berlaku) |
|---|---|---|
| **Alur Klasifikasi** | Satu tombol "Mulai Proses" | Tiga tombol bertahap: **Proses Data** (Data Ulasan), **Latih Model** (Data Training), **Mulai Klasifikasi** (Proses Klasifikasi). |
| **Preprocessing & Split** | Bagian dari proses klasifikasi | Dijalankan dari menu **Data Ulasan** lewat tombol Proses Data (background task). |
| **Pelatihan Model** | Satu proses dengan klasifikasi | Dijalankan dari menu **Data Training** lewat tombol Latih Model (background task). |
| **Prediksi & Evaluasi** | Satu proses | Dijalankan dari menu **Proses Klasifikasi** lewat tombol Mulai Klasifikasi (background task). |
| **Sumber Grafik Dashboard** | Label Llama | **Hasil prediksi SVM** untuk seluruh ulasan (`reviews.label_prediksi`). |
| **Tabel Database** | 6 tabel v1 | 6 tabel v2: `users`, `reviews`, `klasifikasi`, `hasil_klasifikasi`, `evaluasi_kelas`, `laporan`. |
| **Role & Akses Pengguna** | Hanya 1 akun admin tanpa peran | Dua peran: **Admin** dan **User**. User hanya dapat mengakses Dashboard; Admin dapat mengakses seluruh menu. |
| **Registrasi Pengguna** | Tidak ada registrasi | Halaman **Registrasi** publik (`/register`): nama, username, password (min 8 karakter), konfirmasi password. Akun selalu berperan `'user'`. |
| **Halaman Laporan** | Panel struktur dokumen & kartu format berkas | **4 Kartu (Grid 2x2)**: Laporan 1 (Filter kampus & tanggal), Laporan 2-4 (Nonaktif dengan keterangan "Jalankan klasifikasi terlebih dahulu" sebelum selesai). Kop surat resmi UNINDRA. |

---

## 2. Alur Kerja Aplikasi (Workflow Tiga Tombol)

| Menu | Tombol | Aksi Sistem | Status Klasifikasi |
|---|---|---|---|
| **Data Ulasan** | Unggah CSV / Impor Referensi | Validasi dan simpan ke tabel `reviews` (label acuan di `reviews.label`). | – |
| **Data Ulasan** | **Proses Data** *(Tombol 1)* | Preprocessing 6 tahap pada seluruh ulasan (mengisi `ulasan_bersih`), stratified split 80:20 (`seed=42`). Membuat entri `klasifikasi` baru dan entri `hasil_klasifikasi` untuk tiap ulasan (`subset` = train/test, `label_prediksi` kosong). | `data_siap` |
| **Data Training** | **Latih Model** *(Tombol 2)* | Fit TF-IDF **hanya pada subset data latih** (`max_features=3000`), latih SVM kernel Linear (`class_weight='balanced'`), simpan vectorizer dan model joblib ke disk. | `model_terlatih` |
| **Data Testing** | (Hanya Tampilan) | Menampilkan subset data uji (429 ulasan) dan label aktual. | – |
| **Proses Klasifikasi** | **Mulai Klasifikasi** *(Tombol 3)* | Prediksi data uji, evaluasi performa (akurasi, macro precision, recall, F1, confusion matrix), jalankan 10-Fold Stratified CV (Pipeline fit per fold), prediksi seluruh ulasan (`reviews.label_prediksi`), dan buat gambar Word Cloud. Otomatis redirect ke Hasil Klasifikasi. | `selesai` |
| **Hasil Klasifikasi** | (Hanya Tampilan) | Kartu metrik evaluasi data uji, Confusion Matrix 3x3, evaluasi per-kelas, tabel 5 kata bobot TF-IDF tertinggi, dan tabel data uji. | – |
| **Laporan** | **Cetak PDF** (4 Kartu) | Menghasilkan dokumen PDF resmi berstandar UNINDRA untuk masing-masing dari 4 modul laporan. | – |

### Aturan Alur Wajib
1. **TF-IDF di-fit hanya pada data latih.** Data uji hanya di-*transform*. Dilarang fit TF-IDF sebelum split data.
2. **Metrik evaluasi dihitung hanya dari data uji.** Prediksi pada data latih hanya untuk keperluan eksplorasi dan tidak digunakan dalam perhitungan metrik pengujian.
3. **Tombol dikunci berurutan.** Latih Model hanya aktif saat status `data_siap`. Mulai Klasifikasi hanya aktif saat status `model_terlatih`.
4. **Pencegahan Data Leakage pada 10-Fold CV.** TF-IDF di-fit di dalam setiap fold menggunakan `sklearn.pipeline.Pipeline`.
5. **Background Task.** Proses komputasi berat (Proses Data, Latih Model, Mulai Klasifikasi) dieksekusi di background thread dengan polling status real-time.
6. **Dashboard sebelum klasifikasi selesai** menampilkan kondisi kosong yang ramah tanpa error.

---

## 3. Sistem Role & Hak Akses Pengguna

Sistem membedakan dua tingkatan aktor:
- **`user` (Pengguna Terdaftar / Mahasiswa / Tamu)**:
  - Hanya dapat mengakses menu **Dashboard**.
  - Sidebar navigasi hanya menampilkan menu Dashboard.
  - Akun dibuat secara mandiri melalui halaman Registrasi publik.
- **`admin` (Administrator Sistem / Pengelola)**:
  - Memiliki akses penuh ke seluruh menu: Dashboard, Data Ulasan, Klasifikasi (Training, Testing, Proses, Hasil), dan Laporan.
  - Akun admin di-seed otomatis dari konfigurasi `.env` saat aplikasi pertama kali dijalankan.
  - **TIDAK ADA menu "Kelola Pengguna"** dalam aplikasi.

### Halaman Registrasi (`/register`)
- Input: Nama Lengkap, Username, Kata Sandi, Konfirmasi Kata Sandi.
- Validasi:
  - Seluruh kolom wajib diisi.
  - Username harus unik (tidak boleh duplikat).
  - Kata sandi minimal 8 karakter.
  - Kata sandi dan konfirmasi kata sandi harus identik.
  - Kata sandi disimpan dalam bentuk hash aman menggunakan algoritma Werkzeug PBKDF2.
  - **Nilai peran (role) tidak boleh dikirim dari form**, melainkan secara permanen di-*hardcode* oleh backend bernilai `'user'`.

### Pembatasan Akses Sisi Server (Security Enforcement)
- Seluruh endpoint dan rute admin diproteksi menggunakan decorator `@login_required` dan `@admin_required` (berbasis `role_required(['admin'])`).
- Jika pengguna dengan role `user` mencoba mengakses rute admin:
  - **Akses Halaman Web**: Otomatis di-redirect ke Dashboard (`/dashboard`) disertai pesan alert flash: *"Akses ditolak. Halaman tersebut hanya dapat diakses oleh Administrator."*
  - **Akses Request API / AJAX**: Mengembalikan response status **`403 Forbidden`** berformat JSON: `{"error": "Forbidden", "message": "Akses ditolak..."}`.

---

## 4. Halaman Laporan (Redesain 4 Kartu Grid 2x2)

Panel lama *"Struktur Dokumen Laporan PDF"* dan kartu *"Format Berkas"* **DIHAPUS**.
Saat menu Laporan dibuka, halaman langsung menampilkan 4 kartu dalam tata letak **Grid 2x2**:

1. **Kartu 1: Laporan Ringkasan Ulasan & Sentimen**
   - **Judul**: Laporan Ringkasan Ulasan & Sentimen
   - **Keterangan**: Rekapitulasi distribusi data ulasan dan persentase sentimen berdasarkan kampus dan rentang waktu.
   - **Fitur di Dalam Kartu**:
     - Dropdown filter kampus: Semua Kampus / Kampus A / Kampus B.
     - Input filter tanggal: Tanggal Mulai dan Tanggal Selesai.
     - Tombol **"Cetak PDF"** (aktif selama terdapat data ulasan).
   - **Isi PDF**: Kop surat resmi UNINDRA, parameter filter, tabel rekapitulasi sentimen, tabel distribusi bintang, sampel 10 ulasan terbaru terfilter, lembar pengesahan tanda tangan.

2. **Kartu 2: Laporan Evaluasi Model Klasifikasi SVM**
   - **Judul**: Laporan Evaluasi Model Klasifikasi SVM
   - **Keterangan**: Hasil evaluasi performa model SVM meliputi akurasi, presisi, recall, F1-score, dan confusion matrix.
   - **Status Tombol**:
     - Jika status run = `selesai`: Tombol **"Cetak PDF"** aktif.
     - Jika status run != `selesai`: Tombol disabled dengan keterangan peringatan: *"Jalankan klasifikasi terlebih dahulu"*.
   - **Isi PDF**: Kop surat resmi UNINDRA, konfigurasi model & split 80:20, tabel metrik pengujian data uji, tabel rincian metrik per kelas (Positif, Netral, Negatif), tabel Confusion Matrix 3x3, lembar pengesahan tanda tangan.

3. **Kartu 3: Laporan Validasi Silang (10-Fold CV)**
   - **Judul**: Laporan Validasi Silang (10-Fold CV)
   - **Keterangan**: Hasil pengujian konsistensi generalisasi model SVM menggunakan 10-Fold Stratified Cross-Validation.
   - **Status Tombol**:
     - Jika status run = `selesai`: Tombol **"Cetak PDF"** aktif.
     - Jika status run != `selesai`: Tombol disabled dengan keterangan peringatan: *"Jalankan klasifikasi terlebih dahulu"*.
   - **Isi PDF**: Kop surat resmi UNINDRA, parameter validasi silang (Pipeline anti data leakage), tabel performa tiap fold (Fold 1 s.d. Fold 10: Presisi, Recall, F1, Akurasi), nilai rata-rata akurasi (86,18%), perbandingan terhadap target paper acuan (85,76%), lembar pengesahan tanda tangan.

4. **Kartu 4: Laporan Komprehensif Hasil Analisis**
   - **Judul**: Laporan Komprehensif Hasil Analisis
   - **Keterangan**: Laporan lengkap menyeluruh memuat ringkasan dataset, distribusi ulasan, evaluasi model, dan bobot TF-IDF.
   - **Status Tombol**:
     - Jika status run = `selesai`: Tombol **"Cetak PDF"** aktif.
     - Jika status run != `selesai`: Tombol disabled dengan keterangan peringatan: *"Jalankan klasifikasi terlebih dahulu"*.
   - **Isi PDF**: Dokumen A4 komprehensif memuat ringkasan dataset & parameter sistem, tabel distribusi sentimen seluruh ulasan (SVM), metrik evaluasi data uji, tabel 5 kata bobot TF-IDF tertinggi, Confusion Matrix 3x3, lembar pengesahan tanda tangan.

### Standar Kop Surat Resmi UNINDRA pada Seluruh PDF
Semua dokumen PDF wajib menyertakan:
- Logo resmi Universitas Indraprasta PGRI (UNINDRA) resolusi tajam.
- Teks institusi: *UNIVERSITAS INDRAPRASTA PGRI (UNINDRA)*, *FAKULTAS TEKNIK DAN ILMU KOMPUTER — PROGRAM STUDI TEKNIK INFORMATIKA*.
- Alamat: *Jl. Nangka No. 58C Tanjung Barat, Jagakarsa, Jakarta Selatan | Telp: (021) 7818718*.
- Garis ganda pembatas kop surat (tebal 2pt biru tua dan 0.8pt abu-abu).
- Kolom tanda tangan pengesahan mahasiswa/peneliti (*Rakan Qinthar Ramadhan*, NPM: *202243501198*).

---

## 5. Rancangan Skema Database

Database: `sentimen_unindra` (MySQL 8 / MariaDB)

| Tabel | Kolom | Tipe Data & Keterangan |
|---|---|---|
| **users** | `id` (PK, AI)<br>`username` (VARCHAR 50, UNIQUE)<br>`password_hash` (VARCHAR 255)<br>`nama` (VARCHAR 100)<br>`role` (ENUM('admin','user'), DEFAULT 'user')<br>`created_at` (DATETIME) | Menyimpan data akun pengguna. Seed 1 akun admin (`role='admin'`). Akun registrasi publik selalu mendapat `role='user'`. |
| **reviews** | `id` (PK, AI)<br>`user_id` (FK users.id)<br>`nama` (VARCHAR 150)<br>`kampus` (VARCHAR 50, DEFAULT 'Kampus A')<br>`rating` (INT, DEFAULT 5)<br>`tanggal` (VARCHAR 50)<br>`ulasan_asli` (TEXT)<br>`ulasan_bersih` (TEXT)<br>`label` (VARCHAR 20)<br>`label_prediksi` (VARCHAR 20) | Dataset ulasan. `label` merupakan ground truth acuan (Llama 3-70B); `label_prediksi` merupakan hasil klasifikasi SVM untuk konsumsi Dashboard. |
| **klasifikasi** | `id` (PK, AI)<br>`user_id` (FK users.id)<br>`waktu` (DATETIME)<br>`rasio_train` (FLOAT, DEFAULT 0.8)<br>`seed` (INT, DEFAULT 42)<br>`parameter_tfidf` (TEXT)<br>`model_file` (VARCHAR 255)<br>`waktu_latih` (FLOAT)<br>`accuracy` (FLOAT)<br>`macro_precision` (FLOAT)<br>`macro_recall` (FLOAT)<br>`macro_f1` (FLOAT)<br>`cv_accuracy` (FLOAT)<br>`confusion_matrix_json` (TEXT)<br>`status` (VARCHAR 30, DEFAULT 'data_siap') | Riwayat run eksekusi klasifikasi. Kolom `status` bernilai: `'data_siap'`, `'model_terlatih'`, atau `'selesai'`. |
| **hasil_klasifikasi** | `id` (PK, AI)<br>`klasifikasi_id` (FK klasifikasi.id)<br>`review_id` (FK reviews.id)<br>`subset` (VARCHAR 10: 'train'/'test')<br>`label_aktual` (VARCHAR 20)<br>`label_prediksi` (VARCHAR 20) | Pemetaan ulasan ke dalam subset train/test dan hasil prediksi model per ulasan. |
| **evaluasi_kelas** | `id` (PK, AI)<br>`klasifikasi_id` (FK klasifikasi.id)<br>`kelas` (VARCHAR 20)<br>`precision` (FLOAT)<br>`recall` (FLOAT)<br>`f1` (FLOAT)<br>`support` (INT) | Metrik evaluasi terperinci untuk masing-masing kelas sentimen (Positif, Netral, Negatif) dari data uji. |
| **laporan** | `id` (PK, AI)<br>`klasifikasi_id` (FK klasifikasi.id)<br>`user_id` (FK users.id)<br>`nama_file` (VARCHAR 255)<br>`created_at` (DATETIME) | Riwayat pencetakan dokumen PDF resmi oleh pengguna. |

---

## 6. Struktur Modul Machine Learning

```
ml/
  preprocessing.py : preprocess_text(text) -> str ; preprocess_df(df) -> df
  split.py         : split_data(df, test_size=0.2, seed=42) -> (train_df, test_df)   # stratified split
  train.py         : train_model(train_df, params) -> (vectorizer, model)             # fit TF-IDF di train saja
  predict.py       : predict(vectorizer, model, df) -> labels
  evaluate.py      : evaluate(y_true, y_pred) -> metrik, confusion matrix, per kelas
                     cross_validate(df, params, k=10) -> akurasi per fold, rata-rata (Pipeline fit per fold)
  tfidf_terms.py   : top_terms(vectorizer, df, n=5) -> kata dan bobot tertinggi
```

---

## 7. Kebutuhan Dokumentasi Skripsi (`docs_bab4/`)

Dokumentasi Bab IV Skripsi UNINDRA wajib mencakup:
1. **Aktor & Use Case Diagram**:
   - Aktor **User** dan **Admin** (Admin mewarisi User / *Admin inherits User*).
   - Use Case: Registrasi Akun, Login, Lihat Visualisasi Dashboard, Kelola Data Ulasan, Latih Model SVM, Mulai Klasifikasi, Cetak 4 Jenis Laporan PDF.
2. **Activity Diagram**:
   - Alur aktivitas Registrasi, Login, Dashboard, Tiga Tombol Klasifikasi, dan Cetak Laporan.
3. **Class Diagram**:
   - Entitas User (atribut `role`, metode `login()`, `logout()`, `register()`, `is_admin()`), Review, Klasifikasi, HasilKlasifikasi, EvaluasiKelas, dan Laporan.
4. **Flowchart ML Pipeline**:
   - Diagram alir 6 tahap preprocessing, pembobotan TF-IDF, SVM Linear, dan isolasi k-fold CV.
5. **Black Box Testing Scenarios**:
   - Skenario pengujian akses per peran (User dibatasi hanya Dashboard; Admin akses penuh).
   - Skenario pengujian registrasi (username kembar ditolak, password < 8 karakter ditolak, registrasi berhasil peran 'user').
   - Skenario pengujian 3 tombol klasifikasi dan 4 kartu laporan.
