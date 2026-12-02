# Dokumentasi Bab IV: Flowchart Machine Learning Pipeline

Sistem Analisis Sentimen Ulasan Kampus UNINDRA pada Google Maps Menggunakan Algoritma Support Vector Machine (SVM) dan Pembobotan TF-IDF.

---

## 1. Flowchart Arsitektur Pipeline Pemodelan

Flowchart berikut memvisualisasikan alur pemrosesan data end-to-end, mulai dari dataset ulasan Google Maps, tahapan preprocessing teks, pembobotan TF-IDF, pelatihan SVM, evaluasi pengujian, hingga penyajian pada Dashboard:

```mermaid
flowchart TD
    Start([Mulai]) --> DataInput[/Dataset Ulasan Google Maps UNINDRA<br>2.142 Ulasan: Kampus A & Kampus B/]
    
    subgraph PreprocessingTeks ["Tahap 1: Preprocessing Teks (6 Tahap)"]
        DataInput --> Step1["1. Text Cleansing<br>(Pembersihan URL, Karakter Khusus, Simbol, Tanda Baca)"]
        Step1 --> Step2["2. Case Folding<br>(Konversi Seluruh Karakter Menjadi Huruf Kecil / Lowercase)"]
        Step2 --> Step3["3. Normalization<br>(Konversi Kata Slang & Singkatan Berbasis Kamus Baku)"]
        Step3 --> Step4["4. Tokenizing<br>(Pemecahan Kalimat Menjadi Daftar Token Kata)"]
        Step4 --> Step5["5. Stopword Removal<br>(Penghapusan Kata Hubung Tidak Bermakna Sastrawi)"]
        Step5 --> Step6["6. Stemming<br>(Reduksi Kata Berimbuhan ke Kata Dasar Nazief & Adriani)"]
        Step6 --> CleanData[/Ulasan Bersih: reviews.ulasan_bersih/]
    end

    subgraph SplitData ["Tahap 2: Pembagian Subset Data"]
        CleanData --> StratifiedSplit["Stratified Train-Test Split (80:20)<br>Random State = 42"]
        StratifiedSplit --> TrainSet[/Data Latih: 80% (1.713 Ulasan)/]
        StratifiedSplit --> TestSet[/Data Uji: 20% (429 Ulasan)/]
    end

    subgraph FeatureExtraction ["Tahap 3: Ekstraksi Fitur TF-IDF"]
        TrainSet --> FitTFIDF["Fit & Transform TF-IDF pada Data Latih<br>(min_df=1, max_df=0.90, max_features=3.000)"]
        FitTFIDF --> MatrixTrain[/Matriks Fitur Data Latih (1.713 x 3.000)/]
        FitTFIDF -.->|Transform Saja / Tanpa Fit| TransformTest["Transform TF-IDF pada Data Uji"]
        TestSet --> TransformTest
        TransformTest --> MatrixTest[/Matriks Fitur Data Uji (429 x 3.000)/]
    end

    subgraph ModelTraining ["Tahap 4: Pelatihan Model SVM"]
        MatrixTrain --> TrainSVM["Pelatihan Linear Support Vector Classifier<br>(kernel='linear', class_weight='balanced', seed=42)"]
        TrainSVM --> ModelTersimpan[("Model Joblib Disimpan di Disk Server")]
    end

    subgraph EvaluationPhase ["Tahap 5: Evaluasi & Validasi Model"]
        ModelTersimpan --> PredictTest["Prediksi Label pada Data Uji"]
        MatrixTest --> PredictTest
        PredictTest --> CalcMetrics["Perhitungan Metrik Evaluasi & Confusion Matrix"]
        CalcMetrics --> MetricsOutput[/Hasil Pengujian Data Uji:<br>• Akurasi: 85,08%<br>• Macro Precision: 74,73%<br>• Macro Recall: 78,21%<br>• Macro F1-Score: 75,80%/]

        TrainSet & TestSet --> PipeCV["10-Fold Stratified Cross-Validation<br>(Pipeline TF-IDF fit per fold - Anti Data Leakage)"]
        PipeCV --> CVResult[/Rata-Rata Akurasi 10-Fold: 86,18%<br>(Target Paper: 85,76% | +0,42% Valid)/]
    end

    subgraph InferenceDashboard ["Tahap 6: Inferensi Seluruh Ulasan & Visualisasi"]
        ModelTersimpan --> PredictAll["Prediksi Seluruh 2.142 Ulasan Dataset"]
        CleanData --> PredictAll
        PredictAll --> UpdateDB[("Update reviews.label_prediksi di Database")]
        UpdateDB --> WordCloud["Generate Word Cloud Positif & Negatif"]
        UpdateDB --> LookerDashboard["Sajikan Visualisasi Interaktif di Dashboard Looker"]
        LookerDashboard --> PDFReports["Sajikan 4 Kartu Laporan PDF Resmi UNINDRA"]
    end

    PDFReports --> Selesai([Selesai])
```

---

## 2. Rincian Metodologi Machine Learning

### 2.1 Preprocessing 6 Tahap
1. **Text Cleansing**: Menghapus tautan web (HTTP/HTTPS), *mention* (@username), emotikon, karakter numerik yang tidak relevan, dan tanda baca menggunakan ekspresi reguler (*regex*).
2. **Case Folding**: Menyeragamkan seluruh karakter teks menjadi huruf kecil (*lowercase*) sehingga kata seperti "UNINDRA", "Unindra", dan "unindra" diperlakukan sama.
3. **Normalization**: Memperbaiki kata slang, singkatan bahasa gaul, dan kata tidak baku menggunakan kamus normalisasi (`kamus_singkatan.csv`). Contoh: *"bgt"* $\rightarrow$ *"banget"*, *"kampusny"* $\rightarrow$ *"kampusnya"*, *"bgs"* $\rightarrow$ *"bagus"*.
4. **Tokenizing**: Memisahkan teks ulasan menjadi sekumpulan token kata tunggal berdasarkan pemisah spasi (*whitespace delimiter*).
5. **Stopword Removal**: Menyaring dan menghilangkan kata-kata umum yang tidak mengandung bobot sentimen spesifik menggunakan daftar stopword bahasa Indonesia standar Sastrawi. Contoh: *"yang"*, *"di"*, *"ke"*, *"dari"*, *"pada"*, *"untuk"*.
6. **Stemming**: Mentransformasi kata berimbuhan (awalan, sisipan, akhiran) menjadi bentuk kata dasarnya menggunakan algoritma Nazief & Adriani dari pustaka Python Sastrawi. Contoh: *"pelayanan"* $\rightarrow$ *"layan"*, *"diajarkan"* $\rightarrow$ *"ajar"*, *"memuaskan"* $\rightarrow$ *"puas"*.

### 2.2 Ekstraksi Fitur TF-IDF (Term Frequency-Inverse Document Frequency)
Bobot $W_{t,d}$ dari suatu term $t$ dalam dokumen $d$ dihitung melalui rumus:
$$TF\text{-}IDF(t, d, D) = TF(t, d) \times IDF(t, D)$$
Di mana:
$$IDF(t, D) = \log\left(\frac{1 + |D|}{1 + |\{d \in D : t \in d\}|}\right) + 1$$
- **Konfigurasi Parameter**:
  - `min_df = 1`: Term yang muncul minimal di 1 dokumen tetap dipertimbangkan.
  - `max_df = 0.90`: Mengabaikan term yang muncul di lebih dari 90% dokumen korpus (terlalu umum).
  - `max_features = 3000`: Membatasi dimensi ruang fitur menjadi 3.000 kata dengan frekuensi bobot tertinggi.
  - **Prinsip Bebas Data Leakage**: Vectorizer di-*fit* secara eksklusif hanya pada subset data latih (1.713 data), dan subset data uji (429 data) hanya di-*transform* menggunakan matriks perbendaharaan yang telah terbentuk.

### 2.3 Klasifikasi Support Vector Machine (Linear Kernel)
Model memisahkan bidang kelas sentimen menggunakan fungsi hyperplane optimal:
$$f(x) = \mathbf{w}^T \mathbf{x} + b$$
- **Parameter Model**:
  - `kernel = 'linear'`: Kernel linear dipilih karena terbukti paling optimal dan komputasinya efisien untuk data teks berdimensi tinggi (*sparse text representations*).
  - `class_weight = 'balanced'`: Mengompensasi ketidakseimbangan kelas (*class imbalance*) antara sentimen Positif (80%), Netral (11%), dan Negatif (9%) dengan memberikan penalti proporsional:
    $$w_c = \frac{N}{K \times N_c}$$
  - `random_state = 42`: Menjamin replikasi eksperimen yang deterministik dan konsisten.

### 2.4 Validasi Silang 10-Fold Stratified Cross-Validation via Pipeline
Untuk membuktikan konsistensi model terhadap bias pembagian data:
- Dataset utuh (2.142 data) dibagi menjadi 10 fold berstrata (*stratified*).
- Setiap iterasi menggunakan 9 fold sebagai data latih dan 1 fold sebagai data uji.
- Menggunakan `sklearn.pipeline.Pipeline([('tfidf', TfidfVectorizer(...)), ('svm', SVC(...))])`, TF-IDF di-fit ulang secara terisolasi pada 9 fold latih pada setiap iterasi.
- Menghasilkan nilai rata-rata akurasi sebesar **86,18%** (konsisten dan sedikit lebih tinggi dari target paper 85,76% karena pencegahan kebocoran informasi uji).
