# Dokumentasi Bab IV: Skenario Pengujian Black Box

Sistem Analisis Sentimen Ulasan Kampus UNINDRA pada Google Maps Menggunakan Algoritma Support Vector Machine (SVM) dan Pembobotan TF-IDF.

---

## 1. Metodologi Pengujian Black Box

Pengujian *Black Box* difokuskan pada pengujian fungsionalitas sistem dari sudut pandang antarmuka pengguna tanpa melihat kode internal program. Fokus utama pengujian ini meliputi:
1. **Validasi Formulir Registrasi Pengguna** (kelengkapan kolom, panjang kata sandi, kecocokan konfirmasi sandi, keunikan username, penetapan peran).
2. **Autentikasi Pengguna & Pengelolaan Sesi**.
3. **Pembatasan Hak Akses Berbasis Peran (*Role-Based Access Control / RBAC*)** pada sisi klien (sidebar) dan sisi server (decorator `@admin_required` untuk rute web dan API).
4. **Alur Kerja Klasifikasi Tiga Tombol**.
5. **Halaman Laporan (Redesain 4 Kartu Grid 2x2)** dan pembuatan dokumen PDF resmi UNINDRA.

---

## 2. Tabel Pengujian Black Box

### 2.1 Pengujian Modul Registrasi Pengguna (`/register`)

| Kode Uji | Skenario Pengujian | Masukan (*Input*) | Hasil yang Diharapkan | Hasil Pengujian | Status |
|---|---|---|---|---|---|
| **REG-01** | Registrasi dengan mengosongkan salah satu atau seluruh kolom form | Nama: `""`, Username: `""`, Password: `""`, Confirm: `""` | Sistem menolak pengiriman form dan menampilkan peringatan *"Seluruh kolom wajib diisi."* | Form ditolak, muncul peringatan validasi | **Valid** |
| **REG-02** | Registrasi dengan kata sandi kurang dari 8 karakter (password pendek) | Nama: `"Budi"`, Username: `"budi1"`, Password: `"12345"`, Confirm: `"12345"` | Sistem menolak pendaftaran dan menampilkan pesan galat *"Kata sandi minimal terdiri dari 8 karakter."* | Ditolak, muncul pesan minimal 8 karakter | **Valid** |
| **REG-03** | Registrasi dengan konfirmasi kata sandi yang tidak cocok | Password: `"password123"`, Confirm: `"passwordBerbeda"` | Sistem menolak pendaftaran dan menampilkan pesan galat *"Konfirmasi kata sandi tidak cocok dengan kata sandi."* | Ditolak, muncul pesan ketidakcocokan sandi | **Valid** |
| **REG-04** | Registrasi dengan username yang sudah terdaftar (username kembar) | Username: `"mahasiswa1"` (sudah terdaftar di DB) | Sistem menolak pendaftaran dan menampilkan pesan galat *"Username sudah terdaftar. Silakan gunakan username lain."* | Ditolak, muncul pesan username sudah terdaftar | **Valid** |
| **REG-05** | Registrasi dengan data valid dan lengkap | Nama: `"Mahasiswa Baru"`, Username: `"mhs2026"`, Password: `"unindra2026"`, Confirm: `"unindra2026"` | Data berhasil disimpan di tabel `users` dengan `role='user'`, password terenkripsi hash, dan sistem mengarahkan ke halaman `/login` dengan notifikasi sukses. | Akun tersimpan, role='user', redirect ke login | **Valid** |
| **REG-06** | Pengujian injeksi peran (role tampering) via form HTML/POST | Mengirimkan parameter form tambahan `role='admin'` | Backend mengabaikan input form role dan tetap menyimpan `role='user'` secara permanen di database. | Nilai role tetap 'user' (aman) | **Valid** |

---

### 2.2 Pengujian Modul Autentikasi & Login (`/login`)

| Kode Uji | Skenario Pengujian | Masukan (*Input*) | Hasil yang Diharapkan | Hasil Pengujian | Status |
|---|---|---|---|---|---|
| **LOG-01** | Login dengan username yang tidak terdaftar | Username: `"user_fiktif"`, Password: `"apapun"` | Sistem menolak login dan menampilkan notifikasi *"Username atau kata sandi tidak sesuai."* | Ditolak, muncul notifikasi galat | **Valid** |
| **LOG-02** | Login dengan kata sandi yang salah | Username: `"admin"`, Password: `"salah123"` | Sistem menolak login dan menampilkan notifikasi *"Username atau kata sandi tidak sesuai."* | Ditolak, muncul notifikasi galat | **Valid** |
| **LOG-03** | Login dengan akun ber-role `user` yang valid | Username: `"mhs2026"`, Password: `"unindra2026"` | Login berhasil, sesi aktif, sistem mengarahkan ke `/dashboard`, dan lencana profil menampilkan badge `USER`. | Berhasil masuk ke Dashboard | **Valid** |
| **LOG-04** | Login dengan akun ber-role `admin` yang valid | Username: `"admin"`, Password: `"admin123"` | Login berhasil, sesi aktif, sistem mengarahkan ke `/dashboard`, dan lencana profil menampilkan badge `ADMIN`. | Berhasil masuk ke Dashboard | **Valid** |
| **LOG-05** | Logout sistem | Menekan tombol "Keluar" pada dropdown profil | Sesi pengguna dihapus dan sistem mengarahkan kembali ke halaman login. | Sesi berakhir, redirect ke /login | **Valid** |

---

### 2.3 Pengujian Pembatasan Hak Akses per Peran (*Role-Based Access Control*)

| Kode Uji | Skenario Pengujian | Aktor | Tindakan Pengujian | Hasil yang Diharapkan | Hasil Pengujian | Status |
|---|---|---|---|---|---|---|
| **RBAC-01** | Akses halaman Dashboard | **User** | Membuka URL `/dashboard` | Halaman Dashboard terbuka sempurna (HTTP 200 OK) menampilkan KPI, grafik, dan tabel. | Dashboard tampil normal | **Valid** |
| **RBAC-02** | Pemeriksaan menu navigasi sidebar | **User** | Mengamati menu di sidebar kiri | Sidebar **hanya menampilkan menu Dashboard**; menu Data Ulasan, Klasifikasi, dan Laporan tersembunyi. | Hanya menu Dashboard tampil | **Valid** |
| **RBAC-03** | User mencoba akses paksa URL Data Ulasan | **User** | Membuka URL `/reviews` secara langsung via address bar | Sistem menolak akses via `@admin_required`, me-redirect ke `/dashboard`, dan menampilkan pesan flash: *"Akses ditolak. Halaman tersebut hanya dapat diakses oleh Administrator."* | Redirect ke Dashboard + Flash alert | **Valid** |
| **RBAC-04** | User mencoba akses paksa URL Data Training | **User** | Membuka URL `/klasifikasi/training` | Sistem menolak akses, me-redirect ke `/dashboard` disertai flash alert penolakan. | Redirect ke Dashboard + Flash alert | **Valid** |
| **RBAC-05** | User mencoba akses paksa URL Data Testing | **User** | Membuka URL `/klasifikasi/testing` | Sistem menolak akses, me-redirect ke `/dashboard` disertai flash alert penolakan. | Redirect ke Dashboard + Flash alert | **Valid** |
| **RBAC-06** | User mencoba akses paksa URL Proses Klasifikasi | **User** | Membuka URL `/klasifikasi/proses` | Sistem menolak akses, me-redirect ke `/dashboard` disertai flash alert penolakan. | Redirect ke Dashboard + Flash alert | **Valid** |
| **RBAC-07** | User mencoba akses paksa URL Hasil Klasifikasi | **User** | Membuka URL `/klasifikasi/hasil` | Sistem menolak akses, me-redirect ke `/dashboard` disertai flash alert penolakan. | Redirect ke Dashboard + Flash alert | **Valid** |
| **RBAC-08** | User mencoba akses paksa URL Laporan | **User** | Membuka URL `/laporan` | Sistem menolak akses, me-redirect ke `/dashboard` disertai flash alert penolakan. | Redirect ke Dashboard + Flash alert | **Valid** |
| **RBAC-09** | User mengirim request API Proses Data | **User** | Mengirimkan HTTP POST ke `/reviews/proses-data` | Server mengembalikan kode status **`403 Forbidden`** berformat JSON: `{"error": "Forbidden", "message": "Akses ditolak..."}`. | Mengembalikan HTTP 403 Forbidden | **Valid** |
| **RBAC-10** | User mengirim request API Latih Model | **User** | Mengirimkan HTTP POST ke `/klasifikasi/latih-model` | Server mengembalikan kode status **`403 Forbidden`** JSON. | Mengembalikan HTTP 403 Forbidden | **Valid** |
| **RBAC-11** | User mengirim request API Mulai Klasifikasi | **User** | Mengirimkan HTTP POST ke `/klasifikasi/mulai-klasifikasi` | Server mengembalikan kode status **`403 Forbidden`** JSON. | Mengembalikan HTTP 403 Forbidden | **Valid** |
| **RBAC-12** | User memantau status task di background | **User** | Mengirimkan HTTP GET ke `/api/task-status/<id>` | Server mengembalikan kode status **`403 Forbidden`** JSON. | Mengembalikan HTTP 403 Forbidden | **Valid** |
| **RBAC-13** | Admin mengakses seluruh menu sistem | **Admin** | Membuka Dashboard, Data Ulasan, Klasifikasi, dan Laporan | Seluruh halaman terbuka dengan lancar (HTTP 200 OK) dan seluruh fungsi operasional aktif. | Seluruh menu dapat diakses | **Valid** |

---

### 2.4 Pengujian Alur Tiga Tombol Klasifikasi (Machine Learning Workflow)

| Kode Uji | Skenario Pengujian | Masukan (*Input*) | Hasil yang Diharapkan | Hasil Pengujian | Status |
|---|---|---|---|---|---|
| **WKF-01** | Menekan Tombol 2 (Latih Model) sebelum Tombol 1 dijalankan | Tombol Latih Model ditekan saat status masih kosong / belum `data_siap` | Sistem menolak eksekusi dan mengembalikan pesan bahwa data belum siap diproses. | Permintaan ditolak, tampil peringatan | **Valid** |
| **WKF-02** | Menekan Tombol 3 (Mulai Klasifikasi) sebelum model dilatih | Tombol Mulai Klasifikasi ditekan saat status belum `model_terlatih` | Sistem menolak eksekusi dan menampilkan pesan model belum dilatih. | Permintaan ditolak, tampil peringatan | **Valid** |
| **WKF-03** | Eksekusi Tombol 1: **Proses Data** | Klik "Proses Data" pada menu Data Ulasan | Modal progress bar muncul, worker melakukan preprocessing 6 tahap dan split 80:20; status klasifikasi berubah menjadi `data_siap`. | Progress bar berjalan hingga 100%, status data_siap | **Valid** |
| **WKF-04** | Eksekusi Tombol 2: **Latih Model** | Klik "Latih Model" pada menu Data Training | Worker melakukan fit TF-IDF hanya pada data latih dan melatih Linear SVM; berkas model tersimpan di disk; status berubah menjadi `model_terlatih`. | Progress bar berjalan hingga 100%, status model_terlatih | **Valid** |
| **WKF-05** | Eksekusi Tombol 3: **Mulai Klasifikasi** | Klik "Mulai Klasifikasi" pada menu Proses Klasifikasi | Worker memprediksi data uji, menghitung metrik, menjalankan 10-fold CV Pipeline, mengisi `reviews.label_prediksi`; status berubah menjadi `selesai`; otomatis me-redirect ke Hasil Klasifikasi. | Klasifikasi selesai, redirect otomatis ke Hasil | **Valid** |
| **WKF-06** | Verifikasi Dashboard setelah klasifikasi selesai | Buka menu Dashboard | Seluruh grafik sentimen terisi menggunakan data `reviews.label_prediksi` (SVM); Word Cloud dan bar chart 5 kata TF-IDF teratas tampil. | Dashboard terisi lengkap | **Valid** |

---

### 2.5 Pengujian Halaman Laporan (Redesain 4 Kartu Grid 2x2)

| Kode Uji | Skenario Pengujian | Masukan (*Input*) | Hasil yang Diharapkan | Hasil Pengujian | Status |
|---|---|---|---|---|---|
| **LAP-01** | Verifikasi struktur antarmuka menu Laporan | Membuka URL `/laporan` | Panel lama "Struktur Dokumen" dan "Format Berkas" **tidak ada lagi**; langsung tampil **4 Kartu Laporan dalam Grid 2x2**. | 4 Kartu Grid 2x2 langsung tampil | **Valid** |
| **LAP-02** | Cetak Kartu 1: Laporan Ringkasan Ulasan & Sentimen (dengan filter) | Pilih Kampus: `"Kampus A"`, Tanggal Mulai: `""`, Tanggal Selesai: `""`, klik "Cetak PDF" | Dokumen PDF `Laporan_1_Ringkasan_Ulasan_*.pdf` berhasil dibuat menggunakan ReportLab lengkap dengan kop surat resmi UNINDRA, parameter filter, rekapitulasi data, dan tabel sampel ulasan. | PDF terbuat & tersimpan di riwayat | **Valid** |
| **LAP-03** | Status Kartu 2, 3, dan 4 saat klasifikasi **belum selesai** | Status klasifikasi = `data_siap` atau `model_terlatih` | Tombol "Cetak PDF" pada Kartu 2, 3, dan 4 berada dalam kondisi **nonaktif (*disabled*)** disertai kotak peringatan: *"Jalankan klasifikasi terlebih dahulu"*. | Tombol disabled + peringatan tampil | **Valid** |
| **LAP-04** | Cetak Kartu 2: Laporan Evaluasi Model SVM (setelah klasifikasi selesai) | Status klasifikasi = `selesai`, klik "Cetak PDF" pada Kartu 2 | Dokumen PDF `Laporan_2_Evaluasi_Model_*.pdf` berhasil dibuat memuat kop surat UNINDRA, tabel parameter model, metrik evaluasi data uji, evaluasi per-kelas, dan Confusion Matrix 3x3. | PDF evaluasi berhasil dibuat | **Valid** |
| **LAP-05** | Cetak Kartu 3: Laporan Validasi Silang 10-Fold CV | Status klasifikasi = `selesai`, klik "Cetak PDF" pada Kartu 3 | Dokumen PDF `Laporan_3_10Fold_CV_*.pdf` berhasil dibuat memuat kop surat UNINDRA, tabel performa tiap fold (Fold 1-10), rata-rata akurasi 86,18%, dan perbandingan paper acuan. | PDF validasi silang berhasil dibuat | **Valid** |
| **LAP-06** | Cetak Kartu 4: Laporan Komprehensif Hasil Analisis | Status klasifikasi = `selesai`, klik "Cetak PDF" pada Kartu 4 | Dokumen PDF `Laporan_4_Komprehensif_*.pdf` berhasil dibuat memuat ringkasan menyeluruh (dataset, distribusi sentimen SVM, evaluasi model, 5 kata TF-IDF teratas, dan Confusion Matrix). | PDF komprehensif berhasil dibuat | **Valid** |
| **LAP-07** | Pengunduhan berkas PDF dari tabel Riwayat | Klik tombol "Unduh" pada tabel Riwayat Berkas Laporan | Peramban mengunduh berkas PDF yang sesuai dari folder `app/static/reports/` tanpa galat. | Berkas PDF berhasil diunduh | **Valid** |
