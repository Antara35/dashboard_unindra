from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Model Pengguna (Admin) untuk autentikasi sistem."""
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    nama = db.Column(db.String(100), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relasi
    reviews = db.relationship("Review", backref="user", lazy=True)
    klasifikasi_runs = db.relationship("Klasifikasi", backref="user", lazy=True)
    laporan_list = db.relationship("Laporan", backref="user", lazy=True)

    @property
    def is_admin(self) -> bool:
        """Mengecek apakah pengguna adalah admin."""
        return self.role == "admin"

    def set_password(self, password: str):
        """Menghash kata sandi."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Memverifikasi hash kata sandi."""
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"


class Review(db.Model):
    """Model Data Ulasan Google Maps UNINDRA (Kampus A & Kampus B)."""
    __tablename__ = "reviews"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    nama = db.Column(db.String(150), nullable=True)
    kampus = db.Column(db.String(50), nullable=False, default="Kampus A")
    rating = db.Column(db.Integer, nullable=False, default=5)
    tanggal = db.Column(db.String(50), nullable=True)
    ulasan_asli = db.Column(db.Text, nullable=False)
    ulasan_bersih = db.Column(db.Text, nullable=True)
    label = db.Column(db.String(20), nullable=True)          # Ground truth dari Llama 3-70B
    label_prediksi = db.Column(db.String(20), nullable=True) # Prediksi SVM (untuk konsumsi Dashboard)

    # Relasi
    hasil_klasifikasi = db.relationship("HasilKlasifikasi", backref="review", cascade="all, delete-orphan", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "nama": self.nama,
            "kampus": self.kampus,
            "rating": self.rating,
            "tanggal": self.tanggal,
            "ulasan_asli": self.ulasan_asli,
            "ulasan_bersih": self.ulasan_bersih,
            "label": self.label,
            "label_prediksi": self.label_prediksi,
        }

    def __repr__(self):
        return f"<Review {self.id} - {self.kampus}>"


class Klasifikasi(db.Model):
    """Model Riwayat dan Parameter Eksekusi Klasifikasi."""
    __tablename__ = "klasifikasi"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    waktu = db.Column(db.DateTime, default=datetime.utcnow)
    rasio_train = db.Column(db.Float, nullable=False, default=0.8)
    seed = db.Column(db.Integer, nullable=False, default=42)
    parameter_tfidf = db.Column(db.Text, nullable=True)
    model_file = db.Column(db.String(255), nullable=True)
    waktu_latih = db.Column(db.Float, nullable=True)
    accuracy = db.Column(db.Float, nullable=True)
    macro_precision = db.Column(db.Float, nullable=True)
    macro_recall = db.Column(db.Float, nullable=True)
    macro_f1 = db.Column(db.Float, nullable=True)
    cv_accuracy = db.Column(db.Float, nullable=True)
    confusion_matrix_json = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(30), nullable=False, default="data_siap") # 'data_siap', 'model_terlatih', 'selesai'

    # Relasi
    hasil_list = db.relationship("HasilKlasifikasi", backref="klasifikasi", cascade="all, delete-orphan", lazy=True)
    evaluasi_list = db.relationship("EvaluasiKelas", backref="klasifikasi", cascade="all, delete-orphan", lazy=True)
    laporan_list = db.relationship("Laporan", backref="klasifikasi", cascade="all, delete-orphan", lazy=True)

    def __repr__(self):
        return f"<Klasifikasi {self.id} - Status: {self.status}>"


class HasilKlasifikasi(db.Model):
    """Model Pemetaan Data Latih/Uji dan Hasil Prediksi per Ulasan."""
    __tablename__ = "hasil_klasifikasi"

    id = db.Column(db.Integer, primary_key=True)
    klasifikasi_id = db.Column(db.Integer, db.ForeignKey("klasifikasi.id"), nullable=False)
    review_id = db.Column(db.Integer, db.ForeignKey("reviews.id"), nullable=False)
    subset = db.Column(db.String(10), nullable=False) # 'train' atau 'test'
    label_aktual = db.Column(db.String(20), nullable=True)
    label_prediksi = db.Column(db.String(20), nullable=True)

    def __repr__(self):
        return f"<HasilKlasifikasi {self.id} - Run {self.klasifikasi_id} ({self.subset})>"


class EvaluasiKelas(db.Model):
    """Model Metrik Evaluasi per Kelas Sentimen (Positif, Netral, Negatif)."""
    __tablename__ = "evaluasi_kelas"

    id = db.Column(db.Integer, primary_key=True)
    klasifikasi_id = db.Column(db.Integer, db.ForeignKey("klasifikasi.id"), nullable=False)
    kelas = db.Column(db.String(20), nullable=False)
    precision = db.Column(db.Float, nullable=False)
    recall = db.Column(db.Float, nullable=False)
    f1 = db.Column(db.Float, nullable=False)
    support = db.Column(db.Integer, nullable=False)

    def __repr__(self):
        return f"<EvaluasiKelas {self.kelas} - Run {self.klasifikasi_id}>"


class Laporan(db.Model):
    """Model Riwayat Cetak Laporan Hasil Klasifikasi ke Format PDF."""
    __tablename__ = "laporan"

    id = db.Column(db.Integer, primary_key=True)
    klasifikasi_id = db.Column(db.Integer, db.ForeignKey("klasifikasi.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    nama_file = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Laporan {self.id} - {self.nama_file}>"
