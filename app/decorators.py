from functools import wraps
from flask import flash, redirect, url_for, request, jsonify
from flask_login import current_user


def role_required(allowed_roles):
    """
    Decorator untuk membatasi hak akses rute berdasarkan role pengguna.
    - User biasa yang mencoba mengakses halaman admin akan di-redirect ke Dashboard dengan flash alert.
    - Request API yang melanggar hak akses akan mengembalikan response JSON 403 Forbidden.
    """
    if isinstance(allowed_roles, str):
        allowed_roles = [allowed_roles]

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            is_api = (
                request.path.startswith("/api/")
                or request.is_json
                or request.headers.get("X-Requested-With") == "XMLHttpRequest"
                or "application/json" in request.headers.get("Accept", "")
            )
            if not current_user.is_authenticated:
                if is_api:
                    return jsonify({
                        "error": "Unauthorized",
                        "message": "Silakan login terlebih dahulu untuk mengakses endpoint ini."
                    }), 401
                return redirect(url_for("auth.login", next=request.url))

            if current_user.role not in allowed_roles:
                if is_api:
                    return jsonify({
                        "error": "Forbidden",
                        "message": "Akses ditolak. Fitur ini hanya dapat diakses oleh Administrator."
                    }), 403

                flash("Akses ditolak. Halaman tersebut hanya dapat diakses oleh Administrator.", "danger")
                return redirect(url_for("dashboard.index"))

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def admin_required(f):
    """Shorthand decorator khusus hak akses admin."""
    return role_required(["admin"])(f)
