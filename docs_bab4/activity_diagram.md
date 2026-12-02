# Dokumentasi Bab IV: Activity Diagram Sistem

Sistem Analisis Sentimen Ulasan Kampus UNINDRA pada Google Maps Menggunakan Algoritma Support Vector Machine (SVM) dan Pembobotan TF-IDF.

---

## 1. Activity Diagram: Registrasi Akun Pengguna

Diagram aktivitas ini menggambarkan alur pendaftaran akun pengguna baru melalui halaman `/register`, termasuk seluruh tahapan validasi sisi server dan pemberian peran otomatis (`role = 'user'`).

```mermaid
stateDiagram-v2
    [*] --> BukaHalamanRegister
    BukaHalamanRegister --> IsiFormulir : Input nama, username, password, confirm_password
    IsiFormulir --> SubmitForm : Tekan tombol "Buat Akun"
    
    SubmitForm --> ValidasiKelengkapan : Periksa kolom wajib diisi
    state CekLengkap <<choice>>
    ValidasiKelengkapan --> CekLengkap
    CekLengkap --> FormKembali1 : Ada kolom kosong
    FormKembali1 --> IsiFormulir : Tampilkan flash "Seluruh kolom wajib diisi"

    CekLengkap --> ValidasiPanjangPassword : Semua kolom terisi
    state CekPanjang <<choice>>
    ValidasiPanjangPassword --> CekPanjang
    CekPanjang --> FormKembali2 : Password < 8 karakter
    FormKembali2 --> IsiFormulir : Tampilkan flash "Kata sandi minimal 8 karakter"

    CekPanjang --> ValidasiKecocokanPassword : Password >= 8 karakter
    state CekCocok <<choice>>
    ValidasiKecocokanPassword --> CekCocok
    CekCocok --> FormKembali3 : Password != Confirm Password
    FormKembali3 --> IsiFormulir : Tampilkan flash "Konfirmasi kata sandi tidak cocok"

    CekCocok --> ValidasiUnikUsername : Password cocok
    state CekUnik <<choice>>
    ValidasiUnikUsername --> CekUnik
    CekUnik --> FormKembali4 : Username sudah ada di database
    FormKembali4 --> IsiFormulir : Tampilkan flash "Username sudah terdaftar"

    CekUnik --> HashPassword : Username unik & valid
    HashPassword --> SetRoleUser : Enkripsi Werkzeug PBKDF2
    SetRoleUser --> SimpanDatabase : Tetapkan role='user' permanen
    SimpanDatabase --> RedirectLogin : Commit ke tabel users
    RedirectLogin --> [*] : Tampilkan pesan sukses di halaman /login
```

---

## 2. Activity Diagram: Login dan Autentikasi Pengguna

Diagram aktivitas untuk proses otentikasi pengguna, verifikasi kata sandi berbasis hash, dan pembentukan sesi login.

```mermaid
stateDiagram-v2
    [*] --> BukaHalamanLogin
    BukaHalamanLogin --> InputKredensial : Masukkan username & password
    InputKredensial --> KirimLogin : Tekan tombol "Masuk Sistem"
    
    KirimLogin --> QueryUser : Cari pengguna berdasarkan username
    state CekUser <<choice>>
    QueryUser --> CekUser
    CekUser --> LoginGagal : User tidak ditemukan
    
    CekUser --> VerifikasiHash : User ditemukan
    state CekHash <<choice>>
    VerifikasiHash --> CekHash : check_password_hash()
    CekHash --> LoginGagal : Hash sandi tidak cocok
    
    LoginGagal --> BukaHalamanLogin : Flash "Username atau kata sandi tidak sesuai"
    
    CekHash --> InisialisasiSesi : Hash sandi cocok
    InisialisasiSesi --> PeriksaRole : Baca current_user.role
    PeriksaRole --> RenderDashboard : Redirect ke /dashboard
    RenderDashboard --> [*]
```

---

## 3. Activity Diagram: Pembatasan Hak Akses Berbasis Role (RBAC)

Diagram aktivitas yang menunjukkan bagaimana server mengamankan seluruh rute administrator menggunakan decorator `@role_required` / `@admin_required`.

```mermaid
stateDiagram-v2
    [*] --> RequestURL : Pengguna mengirim HTTP Request (URL / Endpoint)
    RequestURL --> CekLogin : Periksa apakah pengguna sudah login (@login_required)
    
    state StatusLogin <<choice>>
    CekLogin --> StatusLogin
    StatusLogin --> RedirectToLogin : Belum login (Anonymous)
    RedirectToLogin --> [*]
    
    StatusLogin --> CekRole : Sudah login
    state EvaluasiRole <<choice>>
    CekRole --> EvaluasiRole : Periksa current_user.role == 'admin'
    
    EvaluasiRole --> AksesDiizinkan : Role == 'admin'
    AksesDiizinkan --> EksekusiHalamanAdmin : Tampilkan halaman / proses rute admin
    EksekusiHalamanAdmin --> [*]
    
    EvaluasiRole --> AksesDitolak : Role == 'user'
    state JenisRequest <<choice>>
    AksesDitolak --> JenisRequest : Periksa tipe request (Web vs API)
    
    JenisRequest --> KirimJSON403 : Request berupa API / AJAX JSON
    KirimJSON403 --> [*] : Return HTTP 403 Forbidden
    
    JenisRequest --> RedirectDashboard : Request halaman web biasa
    RedirectDashboard --> [*] : Redirect /dashboard + Flash "Akses ditolak"
```

---

## 4. Activity Diagram: Alur Tiga Tombol Klasifikasi (Machine Learning Pipeline)

Diagram aktivitas alur kerja terstruktur yang menghubungkan Data Ulasan, Data Training, dan Proses Klasifikasi secara bertahap dan terkunci.

```mermaid
stateDiagram-v2
    [*] --> MenuDataUlasan : Admin membuka Data Ulasan
    MenuDataUlasan --> TekanTombol1 : Tekan Tombol 1: "Proses Data"
    
    state "Background Task: Preprocessing & Split" as Task1 {
        [*] --> Preprocess6Tahap : Cleansing, Folding, Normalisasi, Tokenizing, Stopword, Stemming
        Preprocess6Tahap --> UpdateUlasanBersih : Simpan reviews.ulasan_bersih
        UpdateUlasanBersih --> StratifiedSplit : Split 80:20 (seed=42)
        StratifiedSplit --> BuatRunBaru : Insert klasifikasi (status='data_siap')
        BuatRunBaru --> InsertHasilKlasifikasi : Insert pemetaan subset train & test
        InsertHasilKlasifikasi --> [*]
    }
    TekanTombol1 --> Task1
    Task1 --> DataSiap : Status berubah menjadi 'data_siap'
    
    DataSiap --> MenuDataTraining : Admin membuka menu Data Training
    MenuDataTraining --> TekanTombol2 : Tekan Tombol 2: "Latih Model"
    
    state "Background Task: Latih Model SVM" as Task2 {
        [*] --> AmbilDataLatih : Query ulasan subset='train'
        AmbilDataLatih --> FitTFIDF : Fit TF-IDF HANYA pada data latih (max_features=3000)
        FitTFIDF --> LatihLinearSVM : Fit Linear SVC (class_weight='balanced')
        LatihLinearSVM --> SimpanModelJoblib : Simpan model_run_{id}.joblib
        SimpanModelJoblib --> UpdateStatusModel : Update klasifikasi (status='model_terlatih')
        UpdateStatusModel --> [*]
    }
    TekanTombol2 --> Task2
    Task2 --> ModelTerlatih : Status berubah menjadi 'model_terlatih'
    
    ModelTerlatih --> MenuProsesKlasifikasi : Admin membuka Proses Klasifikasi
    MenuProsesKlasifikasi --> TekanTombol3 : Tekan Tombol 3: "Mulai Klasifikasi"
    
    state "Background Task: Prediksi & Evaluasi" as Task3 {
        [*] --> LoadModel : Muat model & vectorizer terlatih
        LoadModel --> PrediksiDataUji : Prediksi 429 data uji
        PrediksiDataUji --> HitungMetrik : Akurasi (85.08%), Macro F1 (75.80%), Confusion Matrix
        HitungMetrik --> SimpanEvaluasiKelas : Insert tabel evaluasi_kelas (Positif, Netral, Negatif)
        SimpanEvaluasiKelas --> CrossValidation10Fold : 10-Fold Stratified CV Pipeline (fit per fold)
        CrossValidation10Fold --> PrediksiSeluruhUlasan : Prediksi 2.142 ulasan (isi reviews.label_prediksi)
        PrediksiSeluruhUlasan --> GenerateWordClouds : Buat gambar Word Cloud PNG
        GenerateWordClouds --> UpdateStatusSelesai : Update klasifikasi (status='selesai')
        UpdateStatusSelesai --> [*]
    }
    TekanTombol3 --> Task3
    Task3 --> RedirectHasil : Otomatis redirect ke /klasifikasi/hasil
    RedirectHasil --> [*] : Tampilkan metrik & confusion matrix
```

---

## 5. Activity Diagram: Cetak 4 Kartu Laporan PDF

Diagram aktivitas untuk modul pelaporan berformat PDF resmi UNINDRA dengan tata letak 4 kartu (Grid 2x2).

```mermaid
stateDiagram-v2
    [*] --> BukaMenuLaporan : Admin membuka menu /laporan
    BukaMenuLaporan --> Tampil4Kartu : Render tampilan 4 Kartu (Grid 2x2)
    
    state PilihKartu <<choice>>
    Tampil4Kartu --> PilihKartu : Admin memilih kartu laporan yang ingin dicetak
    
    PilihKartu --> AlurLaporan1 : Memilih Kartu 1 (Ringkasan Ulasan & Sentimen)
    AlurLaporan1 --> AturFilter : Pilih filter kampus & rentang tanggal
    AturFilter --> KirimCetak1 : Tekan tombol "Cetak PDF"
    KirimCetak1 --> GeneratePDF1 : ReportLab: Kop Surat UNINDRA + Parameter Filter + Sampel Data
    GeneratePDF1 --> SimpanRiwayat
    
    PilihKartu --> CekStatusKlasifikasi : Memilih Kartu 2, 3, atau 4
    state StatusCheck <<choice>>
    CekStatusKlasifikasi --> StatusCheck : Periksa apakah status klasifikasi == 'selesai'
    
    StatusCheck --> TombolTerkunci : Status belum selesai
    TombolTerkunci --> TampilPeringatan : Tombol disabled + "Jalankan klasifikasi terlebih dahulu"
    TampilPeringatan --> Tampil4Kartu
    
    StatusCheck --> TombolAktif : Status == 'selesai'
    state PilihanLaporanLanjutan <<choice>>
    TombolAktif --> PilihanLaporanLanjutan
    
    PilihanLaporanLanjutan --> GeneratePDF2 : Kartu 2: Laporan Evaluasi SVM (Metrik, Per Kelas, CM)
    PilihanLaporanLanjutan --> GeneratePDF3 : Kartu 3: Laporan 10-Fold CV (Tabel Fold 1-10 & Paper Comparison)
    PilihanLaporanLanjutan --> GeneratePDF4 : Kartu 4: Laporan Komprehensif (Dataset, Distribusi, Evaluasi, CM, TF-IDF)
    
    GeneratePDF2 --> SimpanRiwayat
    GeneratePDF3 --> SimpanRiwayat
    GeneratePDF4 --> SimpanRiwayat
    
    SimpanRiwayat --> UnduhPDF : Simpan entri ke tabel laporan & sediakan unduhan
    UnduhPDF --> [*]
```
