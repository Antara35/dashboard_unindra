import os
import io
import json
import random
from collections import defaultdict
from datetime import datetime

import pandas as pd
from flask import Blueprint, jsonify, request, current_app, send_from_directory
from flask_login import login_user, logout_user, login_required, current_user

from app.models import db, User, Review, Klasifikasi, HasilKlasifikasi, EvaluasiKelas, Laporan
from app.decorators import admin_required
from app.services.background_task import create_task, get_task, run_in_background
from app.services.report_service import (
    generate_laporan_1_ulasan,
    generate_laporan_2_evaluasi,
    generate_laporan_3_cv,
    generate_laporan_4_komprehensif,
)
from app.routes.reviews import _run_proses_data_worker
from app.routes.klasifikasi import _run_latih_model_worker, _run_mulai_klasifikasi_worker
from ml.train import load_model
from ml.tfidf_terms import top_terms
from ml.split import split_data
from ml.evaluate import cross_validate

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _serialize_user(user: User) -> dict:
    return {
        "id": user.id,
        "username": user.username,
        "nama": user.nama,
        "role": user.role,
        "is_admin": user.is_admin,
    }


def _serialize_run(run: Klasifikasi | None) -> dict | None:
    if not run:
        return None
    return {
        "id": run.id,
        "waktu": run.waktu.isoformat() if run.waktu else None,
        "rasio_train": run.rasio_train,
        "seed": run.seed,
        "parameter_tfidf": run.parameter_tfidf,
        "model_file": run.model_file,
        "waktu_latih": run.waktu_latih,
        "accuracy": run.accuracy,
        "macro_precision": run.macro_precision,
        "macro_recall": run.macro_recall,
        "macro_f1": run.macro_f1,
        "cv_accuracy": run.cv_accuracy,
        "confusion_matrix": json.loads(run.confusion_matrix_json) if run.confusion_matrix_json else None,
        "status": run.status,
    }


def _serialize_pagination(pagination) -> dict:
    return {
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total": pagination.total,
        "pages": pagination.pages,
        "has_prev": pagination.has_prev,
        "has_next": pagination.has_next,
    }


# ============================================================
# HEALTH & STATUS
# ============================================================
@api_bp.route("/health")
def health():
    return jsonify({"status": "ok", "service": "unindra-sentiment-api"})


@api_bp.route("/task-status/<task_id>")
@login_required
@admin_required
def task_status(task_id):
    """Mengembalikan status progress background task dalam format JSON."""
    status = get_task(task_id)
    return jsonify(status)


@api_bp.route("/wordcloud/<path:filename>")
@login_required
def get_wordcloud(filename):
    """Mengirim file gambar Word Cloud dari direktori penyimpanan."""
    return send_from_directory(current_app.config["WORDCLOUD_DIR"], filename)


# ============================================================
# AUTHENTICATION
# ============================================================
@api_bp.route("/auth/me", methods=["GET"])
def auth_me():
    if current_user.is_authenticated:
        return jsonify({"authenticated": True, "user": _serialize_user(current_user)})
    return jsonify({"authenticated": False, "user": None})


@api_bp.route("/auth/login", methods=["POST"])
def auth_login():
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))

    if not username or not password:
        return jsonify({"success": False, "message": "Username dan kata sandi wajib diisi."}), 400

    user = User.query.filter_by(username=username).first()
    if user and user.check_password(password):
        login_user(user)
        return jsonify({
            "success": True,
            "message": f"Login berhasil. Selamat datang, {user.nama}!",
            "user": _serialize_user(user),
        })

    return jsonify({"success": False, "message": "Username atau kata sandi tidak sesuai."}), 401


@api_bp.route("/auth/register", methods=["POST"])
def auth_register():
    data = request.get_json(silent=True) or {}
    nama = str(data.get("nama", "")).strip()
    username = str(data.get("username", "")).strip()
    password = str(data.get("password", ""))
    confirm_password = str(data.get("confirm_password", ""))

    if not nama or not username or not password:
        return jsonify({"success": False, "message": "Seluruh kolom wajib diisi."}), 400

    if len(password) < 8:
        return jsonify({"success": False, "message": "Kata sandi minimal terdiri dari 8 karakter."}), 400

    if password != confirm_password:
        return jsonify({"success": False, "message": "Konfirmasi kata sandi tidak cocok."}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({"success": False, "message": "Username sudah terdaftar. Gunakan username lain."}), 409

    new_user = User(nama=nama, username=username, role="user")
    new_user.set_password(password)
    db.session.add(new_user)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": "Registrasi akun berhasil. Silakan masuk menggunakan akun baru Anda.",
    }), 201


@api_bp.route("/auth/logout", methods=["POST"])
@login_required
def auth_logout():
    logout_user()
    return jsonify({"success": True, "message": "Anda telah keluar dari sistem."})


# ============================================================
# DASHBOARD
# ============================================================
@api_bp.route("/dashboard", methods=["GET"])
@login_required
def api_dashboard():
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    has_results = latest_run is not None and latest_run.status == "selesai"

    kampus_filter = request.args.get("kampus", "").strip()
    sentiment_filter = request.args.get("sentiment", "").strip()
    stars_filter = request.args.get("stars", "").strip()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    if not has_results:
        return jsonify({
            "has_results": False,
            "total_raw": Review.query.count(),
            "latest_run": _serialize_run(latest_run),
        })

    query = Review.query.filter(Review.label_prediksi.isnot(None))
    if kampus_filter:
        query = query.filter(Review.kampus == kampus_filter)
    if sentiment_filter:
        query = query.filter(Review.label_prediksi == sentiment_filter)
    if stars_filter and stars_filter.isdigit():
        query = query.filter(Review.rating == int(stars_filter))
    if start_date:
        query = query.filter(Review.tanggal >= start_date)
    if end_date:
        query = query.filter(Review.tanggal <= end_date)

    reviews = query.all()
    total_reviews = len(reviews)
    avg_stars = round(sum(r.rating for r in reviews) / total_reviews, 2) if total_reviews > 0 else 0.0

    count_positif = sum(1 for r in reviews if r.label_prediksi == "Positif")
    count_netral = sum(1 for r in reviews if r.label_prediksi == "Netral")
    count_negatif = sum(1 for r in reviews if r.label_prediksi == "Negatif")

    stars_counts = [0, 0, 0, 0, 0]
    for r in reviews:
        if 1 <= r.rating <= 5:
            stars_counts[r.rating - 1] += 1

    trend_dict = defaultdict(int)
    for r in reviews:
        if r.tanggal:
            try:
                trend_dict[r.tanggal[:7]] += 1
            except Exception:
                pass
    sorted_trend_keys = sorted(trend_dict.keys())
    trend_labels = sorted_trend_keys[-20:]
    trend_counts = [trend_dict[k] for k in trend_labels]

    top5_terms = []
    if latest_run.model_file:
        model_path = os.path.join(current_app.config["MODEL_DIR"], latest_run.model_file)
        if os.path.exists(model_path):
            try:
                vec, _ = load_model(model_path)
                df_curr = pd.DataFrame({
                    "ulasan_bersih": [
                        r.ulasan_bersih or r.ulasan_asli
                        for r in reviews
                        if r.ulasan_bersih or r.ulasan_asli
                    ]
                })
                if not df_curr.empty:
                    top5_terms = top_terms(vec, df_curr, text_col="ulasan_bersih", n=5)
            except Exception as e:
                print("Error calculating top terms for API dashboard:", e)

    neg_reviews = sorted(
        [r for r in reviews if r.label_prediksi == "Negatif"],
        key=lambda x: x.tanggal or "",
        reverse=True,
    )[:20]
    terbaru = sorted(reviews, key=lambda x: x.tanggal or "", reverse=True)[:20]

    wc_pos_exists = os.path.exists(os.path.join(current_app.config["WORDCLOUD_DIR"], "wordcloud_positif.png"))
    wc_neg_exists = os.path.exists(os.path.join(current_app.config["WORDCLOUD_DIR"], "wordcloud_negatif.png"))

    return jsonify({
        "has_results": True,
        "latest_run": _serialize_run(latest_run),
        "kpi": {
            "total_reviews": total_reviews,
            "avg_stars": avg_stars,
            "positif": count_positif,
            "netral": count_netral,
            "negatif": count_negatif,
        },
        "sentiment_chart": {
            "labels": ["Positif", "Netral", "Negatif"],
            "counts": [count_positif, count_netral, count_negatif],
        },
        "stars_chart": {
            "labels": ["Bintang 1", "Bintang 2", "Bintang 3", "Bintang 4", "Bintang 5"],
            "counts": stars_counts,
        },
        "trend_chart": {
            "labels": trend_labels,
            "counts": trend_counts,
        },
        "top_terms": top5_terms,
        "table_negatif": [r.to_dict() for r in neg_reviews],
        "table_terbaru": [r.to_dict() for r in terbaru],
        "wordcloud": {
            "positif": "/api/wordcloud/wordcloud_positif.png" if wc_pos_exists else None,
            "negatif": "/api/wordcloud/wordcloud_negatif.png" if wc_neg_exists else None,
        },
    })


# ============================================================
# REVIEWS (ADMIN)
# ============================================================
@api_bp.route("/reviews", methods=["GET"])
@login_required
@admin_required
def api_reviews_list():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()
    kampus_filter = request.args.get("kampus", "").strip()
    label_filter = request.args.get("label", "").strip()

    query = Review.query
    if search:
        query = query.filter(
            (Review.nama.ilike(f"%{search}%")) | (Review.ulasan_asli.ilike(f"%{search}%"))
        )
    if kampus_filter:
        query = query.filter(Review.kampus == kampus_filter)
    if label_filter:
        query = query.filter(Review.label == label_filter)

    pagination = query.order_by(Review.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()

    return jsonify({
        "items": [r.to_dict() for r in pagination.items],
        "pagination": _serialize_pagination(pagination),
        "summary": {
            "total_reviews": Review.query.count(),
            "total_kampus_a": Review.query.filter_by(kampus="Kampus A").count(),
            "total_kampus_b": Review.query.filter_by(kampus="Kampus B").count(),
            "total_clean": Review.query.filter(Review.ulasan_bersih.isnot(None), Review.ulasan_bersih != "").count(),
        },
        "latest_run": _serialize_run(latest_run),
    })


@api_bp.route("/reviews/upload", methods=["POST"])
@login_required
@admin_required
def api_reviews_upload():
    file = request.files.get("file")
    kampus_pilihan = request.form.get("kampus", "Kampus A")

    if not file or not file.filename:
        return jsonify({"success": False, "message": "Silakan pilih file CSV terlebih dahulu."}), 400

    try:
        content = file.read().decode("utf-8", errors="ignore")
        df = pd.read_csv(io.StringIO(content))

        text_col = next((c for c in ["text", "ulasan", "ulasan_asli", "review"] if c in df.columns), None)
        if not text_col:
            return jsonify({
                "success": False,
                "message": "File CSV wajib memiliki kolom teks ulasan ('text' atau 'ulasan_asli').",
            }), 400

        name_col = "name" if "name" in df.columns else ("nama" if "nama" in df.columns else None)
        stars_col = "stars" if "stars" in df.columns else ("rating" if "rating" in df.columns else None)
        date_col = "publishedAtDate" if "publishedAtDate" in df.columns else ("tanggal" if "tanggal" in df.columns else None)
        label_col = "sentiment" if "sentiment" in df.columns else ("label" if "label" in df.columns else None)

        existing_keys = set((str(r.nama), str(r.ulasan_asli), str(r.tanggal)) for r in Review.query.all())

        imported_count = 0
        skipped_empty = 0
        skipped_duplicate = 0
        new_reviews = []

        for _, row in df.iterrows():
            raw_text = str(row[text_col]).strip() if pd.notna(row[text_col]) else ""
            if not raw_text or raw_text.lower() == "nan":
                skipped_empty += 1
                continue

            nama = str(row[name_col]).strip() if (name_col and pd.notna(row[name_col])) else "Anonim"
            rating = int(row[stars_col]) if (stars_col and pd.notna(row[stars_col]) and str(row[stars_col]).isdigit()) else 5
            tanggal = str(row[date_col]).strip() if (date_col and pd.notna(row[date_col])) else ""
            label = str(row[label_col]).strip() if (label_col and pd.notna(row[label_col])) else None

            row_key = (nama, raw_text, tanggal)
            if row_key in existing_keys:
                skipped_duplicate += 1
                continue

            new_reviews.append(Review(
                user_id=current_user.id,
                nama=nama,
                kampus=kampus_pilihan,
                rating=rating,
                tanggal=tanggal,
                ulasan_asli=raw_text,
                label=label,
            ))
            existing_keys.add(row_key)
            imported_count += 1

        if new_reviews:
            db.session.bulk_save_objects(new_reviews)
            db.session.commit()

        return jsonify({
            "success": True,
            "imported": imported_count,
            "skipped_empty": skipped_empty,
            "skipped_duplicate": skipped_duplicate,
            "message": f"Impor selesai: {imported_count} ulasan ditambahkan (dilewati: {skipped_empty} kosong, {skipped_duplicate} duplikat).",
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Terjadi kesalahan saat mengunggah CSV: {str(e)}"}), 500


@api_bp.route("/reviews/import-referensi", methods=["POST"])
@login_required
@admin_required
def api_reviews_import_referensi():
    ref_excel = os.path.join(current_app.config["BASE_DIR"], "Referensi", "dataset sudah label.xlsx")
    if not os.path.exists(ref_excel):
        return jsonify({"success": False, "message": "File referensi 'dataset sudah label.xlsx' tidak ditemukan."}), 404

    try:
        df = pd.read_excel(ref_excel)
        df_a = pd.read_csv(os.path.join(current_app.config["BASE_DIR"], "Referensi", "dataset unindra a.csv"))
        a_clean = df_a.dropna(subset=["text"])
        a_keys = set(zip(a_clean["name"].astype(str), a_clean["publishedAtDate"].astype(str)))

        existing_keys = set((str(r.nama), str(r.ulasan_asli), str(r.tanggal)) for r in Review.query.all())

        new_reviews = []
        imported_count = 0
        for _, row in df.iterrows():
            raw_text = str(row["text"]).strip()
            name_str = str(row["name"]).strip() if pd.notna(row["name"]) else "Anonim"
            date_str = str(row["publishedAtDate"]).strip() if pd.notna(row["publishedAtDate"]) else ""

            row_key = (name_str, raw_text, date_str)
            if row_key in existing_keys:
                continue

            kampus = "Kampus A" if (name_str, date_str) in a_keys else "Kampus B"
            rating = int(row["stars"]) if pd.notna(row["stars"]) else 5
            clean_text = str(row["final_text"]).strip() if pd.notna(row.get("final_text")) else None
            label = str(row["sentiment"]).strip() if pd.notna(row.get("sentiment")) else None

            new_reviews.append(Review(
                user_id=current_user.id,
                nama=name_str,
                kampus=kampus,
                rating=rating,
                tanggal=date_str,
                ulasan_asli=raw_text,
                ulasan_bersih=clean_text,
                label=label,
            ))
            existing_keys.add(row_key)
            imported_count += 1

        if new_reviews:
            db.session.bulk_save_objects(new_reviews)
            db.session.commit()

        return jsonify({
            "success": True,
            "imported": imported_count,
            "message": f"Berhasil mengimpor {imported_count} ulasan dari dataset referensi.",
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Gagal mengimpor dataset referensi: {str(e)}"}), 500


@api_bp.route("/reviews/<int:review_id>", methods=["DELETE"])
@login_required
@admin_required
def api_reviews_delete(review_id):
    rev = Review.query.get(review_id)
    if not rev:
        return jsonify({"success": False, "message": "Data ulasan tidak ditemukan."}), 404
    db.session.delete(rev)
    db.session.commit()
    return jsonify({"success": True, "message": "Data ulasan berhasil dihapus."})


@api_bp.route("/reviews", methods=["DELETE"])
@login_required
@admin_required
def api_reviews_delete_all():
    try:
        HasilKlasifikasi.query.delete()
        Review.query.delete()
        Klasifikasi.query.delete()
        db.session.commit()
        return jsonify({"success": True, "message": "Seluruh data ulasan dan riwayat klasifikasi berhasil dihapus."})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Gagal menghapus seluruh data: {str(e)}"}), 500


@api_bp.route("/reviews/proses-data", methods=["POST"])
@login_required
@admin_required
def api_reviews_proses_data():
    if Review.query.count() == 0:
        return jsonify({
            "success": False,
            "message": "Belum ada data ulasan di database. Silakan impor data terlebih dahulu.",
        }), 400

    task_id = create_task("proses_data")
    app = current_app._get_current_object()
    run_in_background(_run_proses_data_worker, app, task_id, current_user.id)
    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": "Proses data telah dimulai di background.",
    })


# ============================================================
# KLASIFIKASI SVM (ADMIN)
# ============================================================
@api_bp.route("/klasifikasi/status", methods=["GET"])
@login_required
@admin_required
def api_klasifikasi_status():
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    return jsonify({
        "latest_run": _serialize_run(latest_run),
        "total_reviews": Review.query.count(),
    })


def _get_subset_response(subset: str):
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()

    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    total_reviews = Review.query.count()
    dist = {"Positif": 0, "Netral": 0, "Negatif": 0}
    items = []
    total_subset = 0
    pagination_data = {"page": 1, "per_page": per_page, "total": 0, "pages": 0, "has_prev": False, "has_next": False}

    if latest_run:
        query = (
            db.session.query(Review, HasilKlasifikasi)
            .join(HasilKlasifikasi, Review.id == HasilKlasifikasi.review_id)
            .filter(HasilKlasifikasi.klasifikasi_id == latest_run.id, HasilKlasifikasi.subset == subset)
        )
        if search:
            query = query.filter(
                (Review.nama.ilike(f"%{search}%")) | (Review.ulasan_asli.ilike(f"%{search}%"))
            )
        pagination = query.order_by(Review.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
        pagination_data = _serialize_pagination(pagination)
        total_subset = HasilKlasifikasi.query.filter_by(klasifikasi_id=latest_run.id, subset=subset).count()

        for rev, hk in pagination.items:
            items.append({
                "id": rev.id,
                "nama": rev.nama,
                "kampus": rev.kampus,
                "rating": rev.rating,
                "tanggal": rev.tanggal,
                "ulasan_asli": rev.ulasan_asli,
                "ulasan_bersih": rev.ulasan_bersih,
                "label_aktual": hk.label_aktual,
                "label_prediksi": hk.label_prediksi,
            })

        for row in HasilKlasifikasi.query.filter_by(klasifikasi_id=latest_run.id, subset=subset).all():
            lbl = row.label_aktual or "Positif"
            dist[lbl] = dist.get(lbl, 0) + 1

    default_ratio = 80 if subset == "train" else 20
    ratio_pct = int((total_subset / total_reviews * 100)) if total_reviews > 0 else default_ratio

    return jsonify({
        "latest_run": _serialize_run(latest_run),
        "items": items,
        "pagination": pagination_data,
        "total_subset": total_subset,
        "total_reviews": total_reviews,
        "ratio_pct": ratio_pct,
        "distribution": dist,
    })


@api_bp.route("/klasifikasi/training", methods=["GET"])
@login_required
@admin_required
def api_klasifikasi_training():
    return _get_subset_response("train")


@api_bp.route("/klasifikasi/testing", methods=["GET"])
@login_required
@admin_required
def api_klasifikasi_testing():
    return _get_subset_response("test")


@api_bp.route("/klasifikasi/bagi-ulang-data", methods=["POST"])
@login_required
@admin_required
def api_klasifikasi_bagi_ulang():
    reviews = Review.query.all()
    if not reviews:
        return jsonify({"success": False, "message": "Tidak ada data ulasan untuk dibagi."}), 400

    new_seed = random.randint(1, 9999)
    df = pd.DataFrame([{
        "id": r.id,
        "ulasan_bersih": r.ulasan_bersih or r.ulasan_asli,
        "label": r.label or "Positif",
    } for r in reviews])
    train_df, test_df = split_data(df, test_size=0.2, seed=new_seed, label_col="label")

    klasifikasi_run = Klasifikasi(
        user_id=current_user.id,
        rasio_train=0.8,
        seed=new_seed,
        parameter_tfidf="min_df=1, max_df=0.90, max_features=3000",
        status="data_siap",
    )
    db.session.add(klasifikasi_run)
    db.session.flush()

    hasil_entries = [
        HasilKlasifikasi(
            klasifikasi_id=klasifikasi_run.id,
            review_id=int(r["id"]),
            subset="train",
            label_aktual=r["label"],
            label_prediksi=None,
        )
        for _, r in train_df.iterrows()
    ] + [
        HasilKlasifikasi(
            klasifikasi_id=klasifikasi_run.id,
            review_id=int(r["id"]),
            subset="test",
            label_aktual=r["label"],
            label_prediksi=None,
        )
        for _, r in test_df.iterrows()
    ]

    db.session.bulk_save_objects(hasil_entries)
    for rev in reviews:
        rev.label_prediksi = None
    db.session.commit()

    return jsonify({
        "success": True,
        "seed": new_seed,
        "latest_run": _serialize_run(klasifikasi_run),
        "message": f"Data berhasil dibagi ulang secara acak (Seed baru: {new_seed}).",
    })


@api_bp.route("/klasifikasi/latih-model", methods=["POST"])
@login_required
@admin_required
def api_klasifikasi_latih_model():
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    if not latest_run:
        return jsonify({
            "success": False,
            "message": "Belum ada data yang siap. Jalankan Proses Data di menu Data Ulasan terlebih dahulu.",
        }), 400

    task_id = create_task("latih_model")
    app = current_app._get_current_object()
    run_in_background(_run_latih_model_worker, app, task_id, latest_run.id)
    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": "Pelatihan model telah dimulai di background.",
    })


@api_bp.route("/klasifikasi/mulai-klasifikasi", methods=["POST"])
@login_required
@admin_required
def api_klasifikasi_mulai():
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    if not latest_run or latest_run.status not in ["model_terlatih", "selesai"]:
        return jsonify({
            "success": False,
            "message": "Model belum dilatih. Silakan jalankan Latih Model di menu Data Training terlebih dahulu.",
        }), 400

    task_id = create_task("mulai_klasifikasi")
    app = current_app._get_current_object()
    run_in_background(_run_mulai_klasifikasi_worker, app, task_id, latest_run.id)
    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": "Proses klasifikasi telah dimulai di background.",
    })


@api_bp.route("/klasifikasi/hasil", methods=["GET"])
@login_required
@admin_required
def api_klasifikasi_hasil():
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    if not latest_run or latest_run.status != "selesai":
        return jsonify({
            "has_results": False,
            "latest_run": _serialize_run(latest_run),
            "message": "Proses klasifikasi belum selesai.",
        })

    evaluasi_list = EvaluasiKelas.query.filter_by(klasifikasi_id=latest_run.id).all()
    cm_matrix = json.loads(latest_run.confusion_matrix_json) if latest_run.confusion_matrix_json else [[0, 0, 0], [0, 0, 0], [0, 0, 0]]

    top5_terms = []
    if latest_run.model_file:
        model_path = os.path.join(current_app.config["MODEL_DIR"], latest_run.model_file)
        if os.path.exists(model_path):
            try:
                vec, _ = load_model(model_path)
                all_revs = Review.query.all()
                df_revs = pd.DataFrame({"ulasan_bersih": [r.ulasan_bersih or r.ulasan_asli for r in all_revs]})
                top5_terms = top_terms(vec, df_revs, text_col="ulasan_bersih", n=5)
            except Exception as e:
                print("Error loading top terms for hasil API:", e)

    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()

    query = (
        db.session.query(Review, HasilKlasifikasi)
        .join(HasilKlasifikasi, Review.id == HasilKlasifikasi.review_id)
        .filter(HasilKlasifikasi.klasifikasi_id == latest_run.id, HasilKlasifikasi.subset == "test")
    )
    if search:
        query = query.filter(
            (Review.nama.ilike(f"%{search}%")) | (Review.ulasan_asli.ilike(f"%{search}%"))
        )

    pagination = query.order_by(Review.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
    items = [
        {
            "id": rev.id,
            "nama": rev.nama,
            "kampus": rev.kampus,
            "rating": rev.rating,
            "ulasan_asli": rev.ulasan_asli,
            "ulasan_bersih": rev.ulasan_bersih,
            "label_aktual": hk.label_aktual,
            "label_prediksi": hk.label_prediksi,
            "is_correct": hk.label_aktual == hk.label_prediksi,
        }
        for rev, hk in pagination.items
    ]

    return jsonify({
        "has_results": True,
        "latest_run": _serialize_run(latest_run),
        "evaluasi_kelas": [
            {
                "kelas": e.kelas,
                "precision": e.precision,
                "recall": e.recall,
                "f1": e.f1,
                "support": e.support,
            }
            for e in evaluasi_list
        ],
        "confusion_matrix": cm_matrix,
        "top_terms": top5_terms,
        "items": items,
        "pagination": _serialize_pagination(pagination),
    })


# ============================================================
# LAPORAN PDF (ADMIN)
# ============================================================
@api_bp.route("/laporan", methods=["GET"])
@login_required
@admin_required
def api_laporan_list():
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    laporan_list = Laporan.query.order_by(Laporan.id.desc()).all()
    total_reviews = Review.query.count()
    can_print = latest_run is not None and latest_run.status == "selesai"

    return jsonify({
        "latest_run": _serialize_run(latest_run),
        "total_reviews": total_reviews,
        "can_print": can_print,
        "items": [
            {
                "id": lap.id,
                "klasifikasi_id": lap.klasifikasi_id,
                "nama_file": lap.nama_file,
                "created_at": lap.created_at.isoformat() if lap.created_at else None,
                "download_url": f"/api/laporan/download/{lap.nama_file}",
            }
            for lap in laporan_list
        ],
    })


@api_bp.route("/laporan/cetak/<int:jenis_laporan>", methods=["POST"])
@login_required
@admin_required
def api_laporan_cetak(jenis_laporan):
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    logo_path = os.path.join(current_app.config["BASE_DIR"], "app", "static", "img", "unindra_logo.png")
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    body = request.get_json(silent=True) or {}

    if jenis_laporan == 1:
        kampus_filter = str(body.get("kampus", "")).strip()
        start_date = str(body.get("start_date", "")).strip()
        end_date = str(body.get("end_date", "")).strip()

        query = Review.query
        if kampus_filter:
            query = query.filter(Review.kampus == kampus_filter)
        if start_date:
            query = query.filter(Review.tanggal >= start_date)
        if end_date:
            query = query.filter(Review.tanggal <= end_date)

        filtered_reviews = query.all()
        if not filtered_reviews:
            return jsonify({"success": False, "message": "Tidak ada data ulasan yang cocok dengan kriteria filter."}), 400

        sentiment_dist = {
            "Positif": sum(1 for r in filtered_reviews if (r.label_prediksi or r.label) == "Positif"),
            "Netral": sum(1 for r in filtered_reviews if (r.label_prediksi or r.label) == "Netral"),
            "Negatif": sum(1 for r in filtered_reviews if (r.label_prediksi or r.label) == "Negatif"),
        }
        star_dist = [0, 0, 0, 0, 0]
        for r in filtered_reviews:
            if 1 <= r.rating <= 5:
                star_dist[r.rating - 1] += 1

        periode_label = "Semua Periode"
        if start_date and end_date:
            periode_label = f"{start_date} s.d. {end_date}"
        elif start_date:
            periode_label = f"Mulai {start_date}"
        elif end_date:
            periode_label = f"Sampai {end_date}"

        filter_info = {
            "kampus": kampus_filter if kampus_filter else "Semua Kampus (A & B)",
            "periode": periode_label,
            "total": len(filtered_reviews),
        }
        sorted_samples = sorted(filtered_reviews, key=lambda x: x.tanggal or "", reverse=True)
        filename = f"Laporan_1_Ringkasan_Ulasan_{timestamp_str}.pdf"
        output_path = os.path.join(current_app.config["REPORT_DIR"], filename)

        try:
            generate_laporan_1_ulasan(
                output_path=output_path,
                filter_info=filter_info,
                sentiment_dist=sentiment_dist,
                star_dist=star_dist,
                sample_reviews=sorted_samples,
                logo_path=logo_path,
            )
            new_laporan = Laporan(
                klasifikasi_id=latest_run.id if latest_run else 1,
                user_id=current_user.id,
                nama_file=filename,
            )
            db.session.add(new_laporan)
            db.session.commit()
            return jsonify({
                "success": True,
                "message": f"Laporan 1 berhasil dicetak: {filename}",
                "laporan": {
                    "id": new_laporan.id,
                    "nama_file": filename,
                    "download_url": f"/api/laporan/download/{filename}",
                },
            })
        except Exception as e:
            db.session.rollback()
            return jsonify({"success": False, "message": f"Gagal mencetak Laporan 1: {str(e)}"}), 500

    if not latest_run or latest_run.status != "selesai":
        return jsonify({
            "success": False,
            "message": "Laporan 2, 3, dan 4 hanya dapat dicetak setelah proses klasifikasi selesai.",
        }), 400

    all_reviews = Review.query.all()
    total_ulasan = len(all_reviews)
    run_info = {
        "total_ulasan": total_ulasan,
        "train_count": int(total_ulasan * latest_run.rasio_train),
        "test_count": total_ulasan - int(total_ulasan * latest_run.rasio_train),
        "cv_accuracy": latest_run.cv_accuracy or 0.0,
        "seed": latest_run.seed,
        "waktu_latih": latest_run.waktu_latih or 0.0,
    }
    eval_metrics = {
        "accuracy": latest_run.accuracy or 0.0,
        "macro_precision": latest_run.macro_precision or 0.0,
        "macro_recall": latest_run.macro_recall or 0.0,
        "macro_f1": latest_run.macro_f1 or 0.0,
    }
    cm_matrix = json.loads(latest_run.confusion_matrix_json) if latest_run.confusion_matrix_json else [[0, 0, 0], [0, 0, 0], [0, 0, 0]]

    try:
        if jenis_laporan == 2:
            evaluasi_list = EvaluasiKelas.query.filter_by(klasifikasi_id=latest_run.id).all()
            filename = f"Laporan_2_Evaluasi_Model_Run{latest_run.id}_{timestamp_str}.pdf"
            output_path = os.path.join(current_app.config["REPORT_DIR"], filename)
            generate_laporan_2_evaluasi(
                output_path=output_path,
                run_info=run_info,
                eval_metrics=eval_metrics,
                cm_matrix=cm_matrix,
                evaluasi_kelas=evaluasi_list,
                logo_path=logo_path,
            )
        elif jenis_laporan == 3:
            df_all = pd.DataFrame([{
                "ulasan_bersih": r.ulasan_bersih or r.ulasan_asli,
                "label": r.label or "Positif",
            } for r in all_reviews])
            cv_data = cross_validate(df_all, k=10, seed=latest_run.seed, text_col="ulasan_bersih", label_col="label")
            filename = f"Laporan_3_10Fold_CV_Run{latest_run.id}_{timestamp_str}.pdf"
            output_path = os.path.join(current_app.config["REPORT_DIR"], filename)
            generate_laporan_3_cv(
                output_path=output_path,
                run_info=run_info,
                cv_data=cv_data,
                logo_path=logo_path,
            )
        elif jenis_laporan == 4:
            sentiment_dist = {
                "Positif": sum(1 for r in all_reviews if r.label_prediksi == "Positif"),
                "Netral": sum(1 for r in all_reviews if r.label_prediksi == "Netral"),
                "Negatif": sum(1 for r in all_reviews if r.label_prediksi == "Negatif"),
            }
            top5_terms = []
            if latest_run.model_file:
                model_path = os.path.join(current_app.config["MODEL_DIR"], latest_run.model_file)
                if os.path.exists(model_path):
                    vec, _ = load_model(model_path)
                    df_revs = pd.DataFrame({"ulasan_bersih": [r.ulasan_bersih or r.ulasan_asli for r in all_reviews]})
                    top5_terms = top_terms(vec, df_revs, text_col="ulasan_bersih", n=5)

            filename = f"Laporan_4_Komprehensif_Run{latest_run.id}_{timestamp_str}.pdf"
            output_path = os.path.join(current_app.config["REPORT_DIR"], filename)
            generate_laporan_4_komprehensif(
                output_path=output_path,
                run_info=run_info,
                sentiment_dist=sentiment_dist,
                eval_metrics=eval_metrics,
                cm_matrix=cm_matrix,
                top_terms=top5_terms,
                logo_path=logo_path,
            )
        else:
            return jsonify({"success": False, "message": "Jenis laporan tidak dikenali (pilih 1 sampai 4)."}), 400

        new_laporan = Laporan(
            klasifikasi_id=latest_run.id,
            user_id=current_user.id,
            nama_file=filename,
        )
        db.session.add(new_laporan)
        db.session.commit()
        return jsonify({
            "success": True,
            "message": f"Laporan {jenis_laporan} berhasil dicetak: {filename}",
            "laporan": {
                "id": new_laporan.id,
                "nama_file": filename,
                "download_url": f"/api/laporan/download/{filename}",
            },
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Gagal mencetak Laporan {jenis_laporan}: {str(e)}"}), 500


@api_bp.route("/laporan/download/<path:filename>", methods=["GET"])
@login_required
@admin_required
def api_laporan_download(filename):
    return send_from_directory(current_app.config["REPORT_DIR"], filename, as_attachment=True)
