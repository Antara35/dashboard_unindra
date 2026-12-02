import os
import ssl
from dotenv import load_dotenv

# Muat file .env dari root direktori proyek
load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))


def _build_database_uri() -> str:
    """Bangun SQLAlchemy URI dari DATABASE_URL (cloud) atau variabel DB_* lokal."""
    database_url = os.getenv("DATABASE_URL", "").strip()
    if database_url:
        if database_url.startswith("mysql://"):
            database_url = database_url.replace("mysql://", "mysql+pymysql://", 1)
        elif database_url.startswith("postgres://"):
            database_url = database_url.replace("postgres://", "postgresql://", 1)
        return database_url

    db_user = os.getenv("DB_USER", "root")
    db_password = os.getenv("DB_PASSWORD", "")
    db_host = os.getenv("DB_HOST", "localhost")
    db_port = os.getenv("DB_PORT", "3306")
    db_name = os.getenv("DB_NAME", "sentimen_unindra")
    return f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"


def _build_engine_options(uri: str) -> dict:
    """Aktifkan TLS/SSL otomatis untuk Cloud MySQL (TiDB Cloud / Aiven)."""
    opts: dict = {"pool_pre_ping": True, "pool_recycle": 280}
    need_ssl = (
        os.getenv("DB_SSL", "").lower() == "true"
        or "tidbcloud.com" in uri
        or "aivencloud.com" in uri
    )
    if need_ssl and "ssl_ca=" not in uri:
        ctx = ssl.create_default_context()
        opts["connect_args"] = {"ssl": ctx}
    return opts


class Config:
    """Konfigurasi Aplikasi Flask."""
    SECRET_KEY = os.getenv("SECRET_KEY", "unindra-sentiment-svm-secret-key-2026")

    # Konfigurasi Database MySQL / Cloud DB
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "3306")
    DB_NAME = os.getenv("DB_NAME", "sentimen_unindra")

    SQLALCHEMY_DATABASE_URI = _build_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = _build_engine_options(SQLALCHEMY_DATABASE_URI)

    # Konfigurasi Hybrid CORS & Cookie Session
    FRONTEND_ORIGINS = [
        o.strip()
        for o in os.getenv("FRONTEND_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000").split(",")
        if o.strip()
    ]
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = os.getenv("SESSION_COOKIE_SAMESITE", "Lax")
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"

    # Kredensial Default Akun Admin
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
    ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
    ADMIN_NAMA = os.getenv("ADMIN_NAMA", "Administrator UNINDRA")

    # Path Penyimpanan File
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    MODEL_DIR = os.path.join(BASE_DIR, "ml", "saved_models")
    REPORT_DIR = os.path.join(BASE_DIR, "app", "static", "reports")
    WORDCLOUD_DIR = os.path.join(BASE_DIR, "app", "static", "wordcloud")
