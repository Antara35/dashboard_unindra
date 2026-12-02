from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.models import db, User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            flash(f"Login berhasil. Selamat datang, {user.nama}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard.index"))
        else:
            flash("Username atau kata sandi tidak sesuai.", "danger")

    return render_template("login.html")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Halaman registrasi akun pengguna baru (selalu berperan 'user')."""
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        nama = request.form.get("nama", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        # Validasi
        if not nama or not username or not password:
            flash("Seluruh kolom wajib diisi.", "warning")
            return render_template("register.html", nama=nama, username=username)

        if len(password) < 8:
            flash("Kata sandi minimal terdiri dari 8 karakter.", "danger")
            return render_template("register.html", nama=nama, username=username)

        if password != confirm_password:
            flash("Konfirmasi kata sandi tidak cocok dengan kata sandi.", "danger")
            return render_template("register.html", nama=nama, username=username)

        # Cek username unik
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash("Username sudah terdaftar. Silakan gunakan username lain.", "danger")
            return render_template("register.html", nama=nama)

        # Buat akun baru selalu dengan peran 'user'
        new_user = User(
            nama=nama,
            username=username,
            role="user"
        )
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()

        flash("Registrasi akun berhasil! Silakan masuk menggunakan akun baru Anda.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Anda telah keluar dari sistem.", "info")
    return redirect(url_for("auth.login"))
