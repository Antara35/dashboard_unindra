# Dokumentasi Bab IV: Aktor dan Use Case Diagram

Sistem Analisis Sentimen Ulasan Kampus UNINDRA pada Google Maps Menggunakan Algoritma Support Vector Machine (SVM) dan Pembobotan TF-IDF.

---

## 1. Definisi dan Identifikasi Aktor

Sistem mengidentifikasi dua tingkatan pengguna (*actors*) yang berinteraksi dengan sistem, dengan relasi **Generalisasi / Pewarisan (*Inheritance*)**:

```mermaid
classDiagram
    class User {
        <<Actor>>
        +Melihat Dashboard
        +Melakukan Registrasi
        +Melakukan Login / Logout
    }
    class Admin {
        <<Actor>>
        +Mengelola Data Ulasan
        +Menjalankan Proses Data
        +Melatih Model SVM
        +Menjalankan Klasifikasi
        +Melihat Data Training & Testing
        +Mencetak 4 Jenis Laporan PDF
    }
    User <|-- Admin : Mewarisi (Inherits)
```

### 1.1 Aktor: User (Pengguna Terdaftar / Mahasiswa / Civitas)
*User* merupakan pengguna terdaftar yang memiliki hak akses terbatas untuk memantau performa dan hasil evaluasi sentimen publik terhadap kampus UNINDRA.
- **Karakteristik**:
  - Didaftarkan secara mandiri melalui halaman Registrasi publik.
  - Memiliki hak akses khusus untuk melihat visualisasi dan statistik pada **Dashboard Analisis Sentimen**.
  - Navigasi sidebar hanya menampilkan menu Dashboard.
  - Dibatasi oleh sistem dari seluruh menu pengelolaan data, model machine learning, dan cetak laporan.

### 1.2 Aktor: Admin (Administrator Sistem / Peneliti)
*Admin* merupakan pengelola utama sistem yang bertanggung jawab atas seluruh siklus pemrosesan data ulasan dan machine learning.
- **Karakteristik**:
  - Mewarisi seluruh kapabilitas yang dimiliki oleh *User* (*Admin is-a User*).
  - Akun di-seed otomatis dari environment sistem saat inisialisasi.
  - Memiliki hak akses penuh (*full privileges*) ke seluruh modul sistem:
    1. Melihat Dashboard interaktif.
    2. Mengelola Data Ulasan (impor CSV, impor dataset referensi, pencarian, penghapusan data).
    3. Menjalankan Tombol 1: **Proses Data** (preprocessing 6 tahap dan stratified split 80:20).
    4. Mengakses Data Training dan menjalankan Tombol 2: **Latih Model** (fit TF-IDF dan pelatihan Linear SVM).
    5. Mengakses Data Testing (evaluasi subset uji 429 ulasan).
    6. Menjalankan Tombol 3: **Mulai Klasifikasi** (prediksi data uji, evaluasi performa, 10-Fold CV Pipeline, prediksi seluruh ulasan untuk Dashboard).
    7. Mengakses Hasil Klasifikasi (metrik akurasi, presisi, recall, F1, confusion matrix, top 5 bobot TF-IDF).
    8. Mencetak dan mengunduh **4 Jenis Dokumen Laporan Resmi PDF** berstandar UNINDRA.

---

## 2. Use Case Diagram

Diagram berikut menggambarkan interaksi antara aktor *User* dan *Admin* dengan seluruh use case yang ada pada sistem:

```mermaid
flowchart LR
    %% Actors
    subgraph Aktor
        U([fa:fa-user User])
        A([fa:fa-user-tie Admin])
    end

    %% Inheritance
    A -.->|Generalisasi / Mewarisi| U

    %% System Boundary
    subgraph Sistem Analisis Sentimen UNINDRA
        UC01(UC-01: Registrasi Akun)
        UC02(UC-02: Login Pengguna)
        UC03(UC-03: Melihat Dashboard Sentimen)
        
        UC04(UC-04: Mengelola Data Ulasan)
        UC05(UC-05: Menjalankan Proses Data)
        UC06(UC-06: Melatih Model SVM)
        UC07(UC-07: Menjalankan Klasifikasi)
        UC08(UC-08: Melihat Data Training & Testing)
        UC09(UC-09: Melihat Hasil Klasifikasi)
        UC10(UC-10: Mencetak Laporan PDF 4 Kartu)
        UC11(UC-11: Logout Sistem)
    end

    %% Associations User
    U --> UC01
    U --> UC02
    U --> UC03
    U --> UC11

    %% Associations Admin
    A --> UC04
    A --> UC05
    A --> UC06
    A --> UC07
    A --> UC08
    A --> UC09
    A --> UC10
```

---

## 3. Spesifikasi Rinci Use Case

### UC-01: Registrasi Akun Pengguna
- **Aktor**: Pengunjung / Calon User
- **Deskripsi**: Mendaftarkan akun baru ke dalam database untuk mendapatkan akses ke Dashboard.
- **Prakondisi**: Pengunjung berada pada halaman `/register` dan belum login.
- **Alur Utama**:
  1. Pengguna memasukkan Nama Lengkap, Username, Kata Sandi (min 8 karakter), dan Konfirmasi Kata Sandi.
  2. Pengguna menekan tombol "Buat Akun".
  3. Sistem memvalidasi kelengkapan data, keunikan username, kecocokan konfirmasi sandi, dan panjang minimal sandi.
  4. Sistem melakukan enkripsi hash pada kata sandi (Werkzeug PBKDF2).
  5. Sistem menyimpan akun baru ke tabel `users` dengan `role = 'user'`.
  6. Sistem menampilkan pesan sukses dan mengarahkan pengguna ke halaman login (`/login`).
- **Alur Alternatif**:
  - *3a. Username telah terdaftar*: Sistem menampilkan peringatan "Username sudah terdaftar" dan mempertahankan form.
  - *3b. Kata sandi kurang dari 8 karakter*: Sistem menampilkan pesan validasi "Kata sandi minimal 8 karakter".
  - *3c. Konfirmasi sandi tidak sesuai*: Sistem menampilkan peringatan ketidakcocokan sandi.
- **Pasca-kondisi**: Akun baru tersimpan dengan peran `user`.

---

### UC-02: Login Pengguna
- **Aktor**: User, Admin
- **Deskripsi**: Melakukan autentikasi kredensial pengguna ke dalam sistem.
- **Prakondisi**: Pengguna berada pada halaman `/login`.
- **Alur Utama**:
  1. Pengguna memasukkan username dan kata sandi.
  2. Pengguna menekan tombol "Masuk Sistem".
  3. Sistem mencocokkan username dan memverifikasi hash kata sandi.
  4. Sistem menginisialisasi sesi autentikasi pengguna.
  5. Sistem mengarahkan pengguna ke Dashboard (`/dashboard`).
- **Alur Alternatif**:
  - *3a. Kredensial tidak cocok*: Sistem menampilkan pesan galat "Username atau kata sandi tidak sesuai".
- **Pasca-kondisi**: Pengguna terautentikasi dan sesi login aktif.

---

### UC-03: Melihat Dashboard Analisis Sentimen
- **Aktor**: User, Admin
- **Deskripsi**: Menampilkan ringkasan eksekutif, grafik KPI, distribusi sentimen SVM, rating bintang, tren waktu, 5 kata dengan bobot TF-IDF tertinggi, word cloud, dan tabel ulasan.
- **Prakondisi**: Pengguna telah terautentikasi (login).
- **Alur Utama**:
  1. Pengguna mengakses menu Dashboard (`/dashboard`).
  2. Sistem membaca hasil klasifikasi terbaru (`klasifikasi.status = 'selesai'`).
  3. Sistem menghitung statistik agregasi sentimen berdasarkan kolom `reviews.label_prediksi` (hasil SVM).
  4. Sistem merender visualisasi Looker-style (Donut chart sentimen, Donut chart bintang, Line chart tren, Bar chart top 5 bobot TF-IDF, Word Cloud, dan tabel ulasan).
  5. Pengguna dapat memilih filter kampus, rentang tanggal, sentimen, atau bintang untuk mempersempit visualisasi.
- **Alur Alternatif**:
  - *2a. Klasifikasi belum selesai*: Sistem menampilkan halaman kosong informatif: *"Belum ada hasil klasifikasi. Jalankan proses pada menu Klasifikasi."* tanpa error.

---

### UC-04: Mengelola Data Ulasan
- **Aktor**: Admin
- **Deskripsi**: Mengimpor ulasan dari berkas CSV, mengimpor dataset referensi berlabel (2.142 data), melakukan pencarian, filter kampus/label, serta menghapus ulasan.
- **Prakondisi**: Admin terautentikasi.
- **Alur Utama**:
  1. Admin membuka menu Data Ulasan (`/reviews`).
  2. Admin memilih unggah berkas CSV atau menekan tombol "Impor Dataset Referensi".
  3. Sistem memeriksa format berkas, menolak baris tanpa teks, dan menyaring ulasan duplikat `(nama, ulasan_asli, tanggal)`.
  4. Sistem menyimpan data ke tabel `reviews` dan menampilkan ringkasan jumlah ulasan yang berhasil ditambahkan.

---

### UC-05: Menjalankan Proses Data (Tombol 1)
- **Aktor**: Admin
- **Deskripsi**: Menjalankan tahapan preprocessing 6 tahap pada seluruh ulasan dan melakukan stratified split 80:20.
- **Prakondisi**: Terdapat data ulasan pada tabel `reviews`.
- **Alur Utama**:
  1. Admin menekan tombol "Proses Data" pada menu Data Ulasan.
  2. Sistem memulai background thread dan menampilkan modal progress bar.
  3. Worker background mengeksekusi 6 tahap preprocessing (cleansing, case folding, normalisasi alfanumerik, tokenizing, stopword removal, stemming Sastrawi) dan menyimpan ke `reviews.ulasan_bersih`.
  4. Sistem melakukan stratified train-test split 80:20 (`random_state=42`).
  5. Sistem membuat baris `klasifikasi` baru dengan `status = 'data_siap'` serta mengisi `hasil_klasifikasi` (subset train/test).
  6. Sistem memperbarui progress bar menjadi 100% dan menampilkan ringkasan data siap.

---

### UC-06: Melatih Model SVM (Tombol 2)
- **Aktor**: Admin
- **Deskripsi**: Mengekstrak fitur TF-IDF pada subset data latih dan melatih model Support Vector Machine (Linear Kernel).
- **Prakondisi**: Status klasifikasi pada run aktif adalah `data_siap`.
- **Alur Utama**:
  1. Admin membuka menu Data Training (`/klasifikasi/training`).
  2. Admin menekan tombol "Latih Model".
  3. Sistem memulai background task dan menjalankan fit TF-IDF **hanya pada data latih** (`max_features=3000`).
  4. Sistem melatih model Linear SVM (`class_weight='balanced'`).
  5. Sistem menyimpan model dan vectorizer ke direktori model server (`model_run_{id}.joblib`).
  6. Sistem memperbarui status klasifikasi menjadi `model_terlatih`.

---

### UC-07: Menjalankan Mulai Klasifikasi (Tombol 3)
- **Aktor**: Admin
- **Deskripsi**: Menguji model pada data uji, menghitung metrik evaluasi dan confusion matrix, menjalankan 10-Fold CV Pipeline, serta memprediksi seluruh data ulasan untuk Dashboard.
- **Prakondisi**: Status klasifikasi pada run aktif adalah `model_terlatih`.
- **Alur Utama**:
  1. Admin membuka menu Proses Klasifikasi (`/klasifikasi/proses`).
  2. Admin menekan tombol "Mulai Klasifikasi".
  3. Worker background memprediksi 429 data uji dan menghitung metrik evaluasi (Akurasi 85,08%, Macro F1 75,80%, Confusion Matrix 3x3, evaluasi per kelas).
  4. Worker mengeksekusi 10-Fold Stratified Cross Validation dengan Pipeline TF-IDF fit per fold (hasil rata-rata akurasi: 86,18%).
  5. Worker memprediksi seluruh ulasan pada dataset dan memperbarui `reviews.label_prediksi`.
  6. Worker menggenerasi gambar Word Cloud sentimen positif dan negatif.
  7. Sistem memperbarui status menjadi `selesai` dan otomatis mengarahkan admin ke halaman Hasil Klasifikasi (`/klasifikasi/hasil`).

---

### UC-08: Mencetak Laporan PDF 4 Kartu
- **Aktor**: Admin
- **Deskripsi**: Menghasilkan dokumen laporan resmi format PDF berstandar UNINDRA untuk salah satu dari 4 modul laporan.
- **Prakondisi**: Admin berada pada menu Laporan (`/laporan`).
- **Alur Utama**:
  1. Admin memilih salah satu dari 4 kartu laporan:
     - **Laporan 1 (Ringkasan Ulasan & Sentimen)**: Admin memilih filter kampus dan tanggal, lalu menekan "Cetak PDF".
     - **Laporan 2 (Evaluasi Model SVM)**: Admin menekan "Cetak PDF" (aktif jika status `selesai`).
     - **Laporan 3 (Validasi Silang 10-Fold CV)**: Admin menekan "Cetak PDF" (aktif jika status `selesai`).
     - **Laporan 4 (Komprehensif Analisis Sentimen)**: Admin menekan "Cetak PDF" (aktif jika status `selesai`).
  2. Sistem merender dokumen PDF resmi ReportLab berukuran A4 dengan kop surat resmi UNINDRA.
  3. Sistem menyimpan nama berkas ke tabel `laporan`.
  4. Sistem menampilkan notifikasi sukses dan menambahkan entri ke tabel Riwayat Berkas Laporan PDF.
- **Alur Alternatif**:
  - *1a. Klasifikasi belum selesai untuk Laporan 2-4*: Tombol cetak berstatus nonaktif (disabled) disertai keterangan: *"Jalankan klasifikasi terlebih dahulu"*.
