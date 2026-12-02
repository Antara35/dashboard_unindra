-- ====================================================================
-- SKEMA DATABASE: sentimen_unindra
-- Aplikasi Analisis Sentimen Ulasan Kampus UNINDRA pada Google Maps
-- Sesuai PRD REVISI v2 (MySQL 8 / MariaDB Laragon)
-- ====================================================================

CREATE DATABASE IF NOT EXISTS `sentimen_unindra` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `sentimen_unindra`;

-- 1. TABEL: users (Login Admin & User)
CREATE TABLE IF NOT EXISTS `users` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `username` VARCHAR(50) NOT NULL UNIQUE,
    `password_hash` VARCHAR(255) NOT NULL,
    `nama` VARCHAR(100) NOT NULL,
    `role` ENUM('admin', 'user') NOT NULL DEFAULT 'user',
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. TABEL: reviews (Data ulasan mentah, bersih, label Llama, dan label prediksi SVM)
CREATE TABLE IF NOT EXISTS `reviews` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NULL,
    `nama` VARCHAR(150) NULL,
    `kampus` VARCHAR(50) NOT NULL DEFAULT 'Kampus A',
    `rating` INT NOT NULL DEFAULT 5,
    `tanggal` VARCHAR(50) NULL,
    `ulasan_asli` TEXT NOT NULL,
    `ulasan_bersih` TEXT NULL,
    `label` VARCHAR(20) NULL,           -- Ground Truth dari Llama 3 (Positif, Netral, Negatif)
    `label_prediksi` VARCHAR(20) NULL,  -- Hasil Prediksi SVM (untuk konsumsi Dashboard)
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. TABEL: klasifikasi (Riwayat eksekusi per run / 3 tahap)
CREATE TABLE IF NOT EXISTS `klasifikasi` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `user_id` INT NULL,
    `waktu` DATETIME DEFAULT CURRENT_TIMESTAMP,
    `rasio_train` FLOAT NOT NULL DEFAULT 0.8,
    `seed` INT NOT NULL DEFAULT 42,
    `parameter_tfidf` TEXT NULL,
    `model_file` VARCHAR(255) NULL,
    `waktu_latih` FLOAT NULL,
    `accuracy` FLOAT NULL,
    `macro_precision` FLOAT NULL,
    `macro_recall` FLOAT NULL,
    `macro_f1` FLOAT NULL,
    `cv_accuracy` FLOAT NULL,
    `confusion_matrix_json` TEXT NULL,
    `status` VARCHAR(30) NOT NULL DEFAULT 'data_siap', -- 'data_siap', 'model_terlatih', 'selesai'
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. TABEL: hasil_klasifikasi (Pemetaan data latih/uji dan prediksi per ulasan)
CREATE TABLE IF NOT EXISTS `hasil_klasifikasi` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `klasifikasi_id` INT NOT NULL,
    `review_id` INT NOT NULL,
    `subset` VARCHAR(10) NOT NULL,       -- 'train' atau 'test'
    `label_aktual` VARCHAR(20) NULL,
    `label_prediksi` VARCHAR(20) NULL,  -- Diisi saat Mulai Klasifikasi
    FOREIGN KEY (`klasifikasi_id`) REFERENCES `klasifikasi`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`review_id`) REFERENCES `reviews`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. TABEL: evaluasi_kelas (Rincian metrik per kelas dari data uji)
CREATE TABLE IF NOT EXISTS `evaluasi_kelas` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `klasifikasi_id` INT NOT NULL,
    `kelas` VARCHAR(20) NOT NULL,       -- 'Positif', 'Netral', 'Negatif'
    `precision` FLOAT NOT NULL,
    `recall` FLOAT NOT NULL,
    `f1` FLOAT NOT NULL,
    `support` INT NOT NULL,
    FOREIGN KEY (`klasifikasi_id`) REFERENCES `klasifikasi`(`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. TABEL: laporan (Riwayat cetak laporan PDF)
CREATE TABLE IF NOT EXISTS `laporan` (
    `id` INT AUTO_INCREMENT PRIMARY KEY,
    `klasifikasi_id` INT NOT NULL,
    `user_id` INT NULL,
    `nama_file` VARCHAR(255) NOT NULL,
    `created_at` DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (`klasifikasi_id`) REFERENCES `klasifikasi`(`id`) ON DELETE CASCADE,
    FOREIGN KEY (`user_id`) REFERENCES `users`(`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
