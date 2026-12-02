# Dokumentasi Bab IV: Class Diagram Sistem

Sistem Analisis Sentimen Ulasan Kampus UNINDRA pada Google Maps Menggunakan Algoritma Support Vector Machine (SVM) dan Pembobotan TF-IDF.

---

## 1. Diagram Kelas (Class Diagram)

Class Diagram berikut menggambarkan struktur arsitektur berorientasi objek sistem, atribut (termasuk atribut `role` pada kelas `User`), metode kelas, serta hubungan kardinalitas (*multiplicity*) antar kelas entitas:

```mermaid
classDiagram
    class User {
        -int id
        -string username
        -string password_hash
        -string nama
        -string role
        -datetime created_at
        +set_password(password: string) void
        +check_password(password: string) bool
        +is_admin() bool
        +login(username: string, pass: string) bool
        +logout() void
        +register(data: dict) bool
    }

    class Review {
        -int id
        -int user_id
        -string nama
        -string kampus
        -int rating
        -string tanggal
        -text ulasan_asli
        -text ulasan_bersih
        -string label
        -string label_prediksi
        +unggah_csv(file) int
        +impor_referensi() int
        +cari(query: string) list
        +hapus(review_id: int) bool
        +to_dict() dict
    }

    class Klasifikasi {
        -int id
        -int user_id
        -datetime waktu
        -float rasio_train
        -int seed
        -text parameter_tfidf
        -string model_file
        -float waktu_latih
        -float accuracy
        -float macro_precision
        -float macro_recall
        -float macro_f1
        -float cv_accuracy
        -text confusion_matrix_json
        -string status
        +proses_data(reviews: list) int
        +bagi_data(df: DataFrame, seed: int) tuple
        +latih_model(train_df: DataFrame) dict
        +mulai_klasifikasi(test_df: DataFrame) dict
        +hitung_evaluasi(y_true, y_pred) dict
    }

    class HasilKlasifikasi {
        -int id
        -int klasifikasi_id
        -int review_id
        -string subset
        -string label_aktual
        -string label_prediksi
        +tampilkan_hasil() dict
    }

    class EvaluasiKelas {
        -int id
        -int klasifikasi_id
        -string kelas
        -float precision
        -float recall
        -float f1
        -int support
        +tampilkan_evaluasi() dict
    }

    class Laporan {
        -int id
        -int klasifikasi_id
        -int user_id
        -string nama_file
        -datetime created_at
        +cetak_pdf(jenis: int, filters: dict) string
        +download(nama_file: string) file
    }

    %% Relationships and Multiplicities
    User "1" --> "0..*" Review : mengunggah / memiliki
    User "1" --> "0..*" Klasifikasi : menjalankan eksekusi
    User "1" --> "0..*" Laporan : mencetak dokumen

    Klasifikasi "1" *-- "1..*" HasilKlasifikasi : terdiri dari pemetaan
    Review "1" -- "0..*" HasilKlasifikasi : dipetakan dalam

    Klasifikasi "1" *-- "3" EvaluasiKelas : menghasilkan metrik kelas
    Klasifikasi "1" --> "0..*" Laporan : dilaporkan dalam
```

---

## 2. Deskripsi Rinci Kelas Entitas

### 2.1 Kelas `User`
Kelas yang merepresentasikan data akun pengguna sistem untuk manajemen autentikasi dan otorisasi berbasis peran (*Role-Based Access Control*).
- **Atribut**:
  - `id` (int, Primary Key): Pengenal unik akun.
  - `username` (string, Unique): Nama pengguna login unik.
  - `password_hash` (string): Hash aman dari kata sandi menggunakan Werkzeug PBKDF2:SHA256.
  - `nama` (string): Nama lengkap pengguna.
  - `role` (enum: `'admin'`, `'user'`, Default: `'user'`): Hak akses pengguna. Nilai `'user'` hanya dapat mengakses Dashboard, sedangkan `'admin'` mengakses seluruh modul sistem.
  - `created_at` (datetime): Stempel waktu pembuatan akun.
- **Metode**:
  - `set_password(password)`: Mengonversi kata sandi teks biasa menjadi hash aman.
  - `check_password(password)`: Memvalidasi apakah kata sandi cocok dengan hash yang tersimpan.
  - `is_admin()`: Properti boolean yang mengembalikan nilai `True` jika `role == 'admin'`.
  - `login()`: Menginisialisasi sesi autentikasi.
  - `logout()`: Mengakhiri sesi pengguna.
  - `register()`: Memvalidasi data registrasi dan menyimpan akun baru bertipe `'user'`.

---

### 2.2 Kelas `Review`
Kelas yang memodelkan entitas data ulasan publik dari Google Maps untuk Kampus A dan Kampus B UNINDRA.
- **Atribut**:
  - `id` (int, Primary Key): Pengenal unik ulasan.
  - `user_id` (int, Foreign Key): Referensi ke pengguna yang mengunggah ulasan.
  - `nama` (string): Nama pengulas di Google Maps.
  - `kampus` (string): Lokasi kampus ('Kampus A' Rancho atau 'Kampus B' Gedong).
  - `rating` (int): Nilai rating bintang (1 sampai 5).
  - `tanggal` (string): Waktu publikasi ulasan pada Google Maps.
  - `ulasan_asli` (text): Teks mentah ulasan sebelum dibersihkan.
  - `ulasan_bersih` (text): Teks hasil pembersihan 6 tahap preprocessing (cleansing, folding, normalisasi, tokenizing, stopword, stemming).
  - `label` (string): Label sentimen acuan (*ground truth* dari model LLM Llama 3-70B: 'Positif', 'Netral', 'Negatif').
  - `label_prediksi` (string): Hasil klasifikasi oleh algoritma SVM untuk konsumsi visualisasi Dashboard.
- **Metode**:
  - `unggah_csv(file)`: Membaca berkas CSV, memvalidasi kolom teks, dan menyaring ulasan duplikat.
  - `impor_referensi()`: Memasukkan 2.142 ulasan berlabel acuan ke database.
  - `cari(query)`: Menyaring ulasan berdasarkan nama atau kata kunci ulasan.
  - `hapus(review_id)`: Menghapus data ulasan dari database.

---

### 2.3 Kelas `Klasifikasi`
Kelas yang mencatat riwayat eksekusi, konfigurasi parameter, dan metrik hasil pengujian pemodelan machine learning per *run*.
- **Atribut**:
  - `id` (int, Primary Key): ID identifikasi *run* klasifikasi.
  - `user_id` (int, Foreign Key): Admin yang mengeksekusi proses.
  - `waktu` (datetime): Waktu eksekusi klasifikasi dimulai.
  - `rasio_train` (float): Rasio pembagian data latih (default: 0.8 atau 80%).
  - `seed` (int): Nilai seed acak pembagian (*random state*, default: 42).
  - `parameter_tfidf` (text): Konfigurasi ekstraksi fitur (min_df=1, max_df=0.90, max_features=3000).
  - `model_file` (string): Nama berkas biner model joblib yang tersimpan di disk server.
  - `waktu_latih` (float): Durasi komputasi pelatihan model SVM (dalam satuan detik).
  - `accuracy` (float): Skor akurasi pengujian pada data uji (target: 85,08%).
  - `macro_precision` (float): Skor rata-rata presisi makro (target: 74,73%).
  - `macro_recall` (float): Skor rata-rata recall makro (target: 78,21%).
  - `macro_f1` (float): Skor rata-rata F1-score makro (target: 75,80%).
  - `cv_accuracy` (float): Rata-rata akurasi validasi silang 10-Fold Stratified CV via Pipeline (86,18%).
  - `confusion_matrix_json` (text): Matriks kontinjensi 3x3 dalam format JSON serial.
  - `status` (string): Status tahapan klasifikasi aktif (`'data_siap'`, `'model_terlatih'`, `'selesai'`).
- **Metode**:
  - `proses_data()`: Menginisiasi Tombol 1 untuk preprocessing dan stratified split 80:20.
  - `bagi_data()`: Membagi dataset ulasan menjadi subset data latih dan data uji secara proporsional berstrata.
  - `latih_model()`: Menginisiasi Tombol 2 untuk fit TF-IDF pada data latih dan melatih Linear SVM.
  - `mulai_klasifikasi()`: Menginisiasi Tombol 3 untuk memprediksi data uji, menghitung metrik, validasi 10-fold CV, dan klasifikasi seluruh ulasan.

---

### 2.4 Kelas `HasilKlasifikasi`
Kelas penghubung (*associative entity*) yang memetakan setiap ulasan ke dalam subset data latih atau data uji pada suatu *run* klasifikasi tertentu.
- **Atribut**:
  - `id` (int, Primary Key): ID rekaman pemetaan.
  - `klasifikasi_id` (int, Foreign Key): Referensi ke *run* klasifikasi.
  - `review_id` (int, Foreign Key): Referensi ke ulasan yang diuji/dilatih.
  - `subset` (string): Jenis subset ('train' untuk data latih, 'test' untuk data uji).
  - `label_aktual` (string): Label acuan sesungguhnya dari ulasan.
  - `label_prediksi` (string): Label kelas hasil prediksi algoritma SVM (diisi saat Mulai Klasifikasi).

---

### 2.5 Kelas `EvaluasiKelas`
Kelas yang menyimpan rincian metrik performa klasifikasi untuk masing-masing kelas sentimen (Positif, Netral, Negatif) dari subset data uji.
- **Atribut**:
  - `id` (int, Primary Key): ID metrik kelas.
  - `klasifikasi_id` (int, Foreign Key): Referensi ke *run* klasifikasi.
  - `kelas` (string): Nama kelas sentimen ('Positif', 'Netral', 'Negatif').
  - `precision` (float): Skor presisi kelas.
  - `recall` (float): Skor sensitivitas/recall kelas.
  - `f1` (float): Skor F1 harmonic mean kelas.
  - `support` (int): Jumlah sampel riil kelas tersebut pada data uji (contoh: Positif 335, Netral 56, Negatif 38).

---

### 2.6 Kelas `Laporan`
Kelas yang mencatat riwayat dan menghasilkan dokumen cetak laporan hasil pengujian dalam format PDF resmi berstandar UNINDRA.
- **Atribut**:
  - `id` (int, Primary Key): ID rekaman dokumen laporan.
  - `klasifikasi_id` (int, Foreign Key): Referensi ke *run* klasifikasi yang dilaporkan.
  - `user_id` (int, Foreign Key): Akun administrator yang membuat laporan.
  - `nama_file` (string): Nama berkas PDF yang tersimpan di direktori penyimpanan laporan.
  - `created_at` (datetime): Waktu pencetakan dokumen PDF.
- **Metode**:
  - `cetak_pdf(jenis, filters)`: Menghasilkan berkas PDF menggunakan ReportLab berdasarkan jenis kartu (1: Ringkasan Ulasan, 2: Evaluasi Model, 3: 10-Fold CV, 4: Komprehensif).
  - `download(nama_file)`: Menyediakan berkas PDF untuk diunduh langsung oleh peramban pengguna.
