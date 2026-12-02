# Dokumentasi Bab IV: Perancangan, Implementasi, dan Pengujian Sistem

**Judul Penelitian**: Analisis Sentimen Ulasan Kampus Universitas Indraprasta PGRI (UNINDRA) pada Google Maps Menggunakan Algoritma Support Vector Machine (SVM) Berbasis Term Frequency-Inverse Document Frequency (TF-IDF).

Dokumentasi ini disusun secara komprehensif sebagai acuan penyusunan naskah skripsi Bab IV pada Program Studi Teknik Informatika, Fakultas Teknik dan Ilmu Komputer, Universitas Indraprasta PGRI (UNINDRA).

---

## Daftar Berkas Dokumentasi Bab IV

| Nama Berkas | Topik Bahasan | Deskripsi Isi Dokumen |
|---|---|---|
| [`use_case.md`](use_case.md) | **Aktor dan Use Case Diagram** | Identifikasi aktor User dan Admin (dengan relasi pewarisan/generalisasi), use case diagram sistem, serta spesifikasi skenario rinci setiap use case (termasuk Registrasi Pengguna). |
| [`activity_diagram.md`](activity_diagram.md) | **Activity Diagram** | Diagram alur aktivitas UML untuk alur Registrasi Pengguna, Login & Autentikasi, Pembatasan Hak Akses per Peran (RBAC), Alur Klasifikasi Tiga Tombol, dan Cetak 4 Kartu Laporan. |
| [`class_diagram.md`](class_diagram.md) | **Class Diagram** | Diagram kelas lengkap mencakup kelas `User` (dengan atribut `role`), `Review`, `Klasifikasi`, `HasilKlasifikasi`, `EvaluasiKelas`, dan `Laporan`, beserta atribut, tipe data, metode, dan kardinalitas relasinya. |
| [`flowchart_pipeline.md`](flowchart_pipeline.md) | **Flowchart ML Pipeline** | Diagram alir metodologi machine learning mulai dari 6 tahap preprocessing teks, pembobotan TF-IDF, pemodelan Linear SVM, stratified train-test split 80:20, hingga isolasi validasi silang 10-Fold CV Pipeline. |
| [`blackbox_testing.md`](blackbox_testing.md) | **Pengujian Black Box** | Tabel matriks pengujian fungsionalitas sistem: skenario registrasi pengguna (kolom kosong, password pendek, username kembar), pembatasan akses per peran (web redirect & API 403), alur 3 tombol, dan 4 kartu laporan PDF. |

---

## Ringkasan Perubahan Spesifikasi Utama

1. **Sistem Multi-Role Pengguna**:
   - Tabel `users` diperluas dengan kolom `role ENUM('admin', 'user') NOT NULL DEFAULT 'user'`.
   - Pengguna dengan peran `user` hanya diberikan hak akses ke halaman **Dashboard**; menu administrasi disembunyikan dari sidebar.
   - Hak akses rute dan endpoint admin diproteksi di tingkat server melalui decorator `@role_required(['admin'])` / `@admin_required`. Pelanggaran akses web di-redirect ke Dashboard disertai notifikasi flash, sedangkan request API mengembalikan status HTTP `403 Forbidden`.
   - Penambahan halaman **Registrasi** publik (`/register`) dengan validasi keunikan username, panjang sandi minimal 8 karakter, konfirmasi sandi, dan penyimpanan sandi terenkripsi hash PBKDF2.

2. **Halaman Laporan (Redesain 4 Kartu Grid 2x2)**:
   - Panel lama "Struktur Dokumen Laporan PDF" dan kartu "Format Berkas" telah dihapus sepenuhnya.
   - Halaman Laporan langsung menyajikan 4 kartu dalam tata letak Grid 2x2:
     - **Kartu 1**: *Laporan Ringkasan Ulasan & Sentimen* (memiliki filter pilihan kampus dan tanggal di dalam kartu, serta tombol Cetak PDF).
     - **Kartu 2**: *Laporan Evaluasi Model Klasifikasi SVM* (menampilkan akurasi, presisi, recall, F1, dan confusion matrix; nonaktif dengan keterangan *"Jalankan klasifikasi terlebih dahulu"* sebelum proses selesai).
     - **Kartu 3**: *Laporan Validasi Silang (10-Fold CV)* (menampilkan tabel pengujian fold 1-10 dan rata-rata akurasi; nonaktif sebelum proses selesai).
     - **Kartu 4**: *Laporan Komprehensif Hasil Analisis* (menampilkan ringkasan lengkap menyeluruh untuk lampiran sidang skripsi; nonaktif sebelum proses selesai).
   - Seluruh dokumen PDF dihasilkan menggunakan engine **ReportLab** berukuran A4 dan menggunakan **kop surat resmi UNINDRA** (logo resolusi tinggi, nama fakultas, prodi, alamat kampus, dan lembar pengesahan tanda tangan peneliti).
