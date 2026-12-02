import os
import shutil
from flask import Flask, jsonify, request, redirect, url_for
from flask_login import LoginManager
from app.config import Config
from app.models import db, User

try:
    from flask_cors import CORS
except ImportError:
    CORS = None

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Silakan login terlebih dahulu untuk mengakses sistem."
login_manager.login_message_category = "warning"


@login_manager.unauthorized_handler
def handle_unauthorized():
    if request.path.startswith("/api/") or "application/json" in request.headers.get("Accept", ""):
        return jsonify({
            "error": "Unauthorized",
            "message": "Silakan login terlebih dahulu untuk mengakses sistem."
        }), 401
    return redirect(url_for("auth.login", next=request.url))


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


def seed_admin(app):
    """Seed otomatis akun admin dari konfigurasi .env jika belum ada."""
    try:
        with app.app_context():
            db.create_all()
            admin_username = app.config.get("ADMIN_USERNAME", "admin")
            admin_password = app.config.get("ADMIN_PASSWORD", "admin123")
            admin_nama = app.config.get("ADMIN_NAMA", "Administrator UNINDRA")

            user = User.query.filter_by(username=admin_username).first()
            if not user:
                new_admin = User(
                    username=admin_username,
                    nama=admin_nama,
                    role="admin"
                )
                new_admin.set_password(admin_password)
                db.session.add(new_admin)
                db.session.commit()
                print(f"✅ Akun admin seeded: username='{admin_username}', role='admin'")
            else:
                if user.role != "admin":
                    user.role = "admin"
                    db.session.commit()
                print(f"ℹ️  Akun admin '{admin_username}' sudah tersedia (role='{user.role}').")
    except Exception as e:
        print(f"⚠️  Lewati auto-seed admin (database belum siap): {e}")


def create_app(config_class=Config):
    """Application factory Flask."""
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Inisialisasi CORS untuk Frontend Next.js (Hybrid)
    if CORS is not None:
        CORS(
            app,
            resources={r"/api/*": {"origins": app.config.get("FRONTEND_ORIGINS", ["*"])}},
            supports_credentials=True,
        )

    # Inisialisasi Database & Login Manager
    db.init_app(app)
    login_manager.init_app(app)

    # Pastikan direktori penting ada
    for path in [
        app.config["MODEL_DIR"],
        app.config["REPORT_DIR"],
        app.config["WORDCLOUD_DIR"],
        os.path.join(app.config["BASE_DIR"], "app", "static", "img"),
        os.path.join(app.config["BASE_DIR"], "app", "static", "uploads"),
    ]:
        os.makedirs(path, exist_ok=True)

    # Copy logo UNINDRA ke static/img jika belum ada
    logo_src = os.path.join(app.config["BASE_DIR"], "Referensi", "Logo_Universitas_Indraprasta_PGRI_(UNINDRA).png")
    logo_dst = os.path.join(app.config["BASE_DIR"], "app", "static", "img", "unindra_logo.png")
    if os.path.exists(logo_src) and not os.path.exists(logo_dst):
        try:
            shutil.copyfile(logo_src, logo_dst)
        except Exception as e:
            print("Gagal menyalin logo:", e)

    # Registrasi Blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.reviews import reviews_bp
    from app.routes.klasifikasi import klasifikasi_bp
    from app.routes.laporan import laporan_bp
    from app.routes.api import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(klasifikasi_bp)
    app.register_blueprint(laporan_bp)
    app.register_blueprint(api_bp)

    # Seed Akun Admin
    seed_admin(app)

    return app
