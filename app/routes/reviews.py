import os
import io
import pandas as pd
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user

from app.models import db, Review, Klasifikasi, HasilKlasifikasi
from app.decorators import admin_required
from app.services.background_task import create_task, update_task, run_in_background
from ml.preprocessing import preprocess_text
from ml.split import split_data

reviews_bp = Blueprint("reviews", __name__)


@reviews_bp.route("/reviews")
@login_required
@admin_required
def index():
    # Parameter filter & paginasi
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()
    kampus_filter = request.args.get("kampus", "")
    label_filter = request.args.get("label", "")

    query = Review.query

    if search:
        query = query.filter(
            (Review.nama.ilike(f"%{search}%")) |
            (Review.ulasan_asli.ilike(f"%{search}%"))
        )

    if kampus_filter:
        query = query.filter(Review.kampus == kampus_filter)

    if label_filter:
        query = query.filter(Review.label == label_filter)

    pagination = query.order_by(Review.id.asc()).paginate(
        page=page, per_page=per_page, error_out=False
    )

    total_reviews = Review.query.count()
    total_kampus_a = Review.query.filter_by(kampus="Kampus A").count()
    total_kampus_b = Review.query.filter_by(kampus="Kampus B").count()
    total_clean = Review.query.filter(Review.ulasan_bersih.isnot(None), Review.ulasan_bersih != "").count()

    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()

    return render_template(
        "reviews.html",
        reviews=pagination.items,
        pagination=pagination,
        search=search,
        kampus_filter=kampus_filter,
        label_filter=label_filter,
        total_reviews=total_reviews,
        total_kampus_a=total_kampus_a,
        total_kampus_b=total_kampus_b,
        total_clean=total_clean,
        latest_run=latest_run,
    )


@reviews_bp.route("/reviews/upload", methods=["POST"])
@login_required
@admin_required
def upload_csv():
    """Mengunggah file CSV ulasan dan menyimpan ke database."""
    file = request.files.get("file")
    kampus_pilihan = request.form.get("kampus", "Kampus A")

    if not file or not file.filename:
        flash("Silakan pilih file CSV terlebih dahulu.", "warning")
        return redirect(url_for("reviews.index"))

    try:
        # Baca CSV
        content = file.read().decode("utf-8", errors="ignore")
        df = pd.read_csv(io.StringIO(content))

        # Validasi kolom
        text_col = None
        for col in ["text", "ulasan", "ulasan_asli", "review"]:
            if col in df.columns:
                text_col = col
                break

        if not text_col:
            flash("File CSV wajib memiliki kolom teks ulasan ('text' atau 'ulasan_asli').", "danger")
            return redirect(url_for("reviews.index"))

        name_col = "name" if "name" in df.columns else ("nama" if "nama" in df.columns else None)
        stars_col = "stars" if "stars" in df.columns else ("rating" if "rating" in df.columns else None)
        date_col = "publishedAtDate" if "publishedAtDate" in df.columns else ("tanggal" if "tanggal" in df.columns else None)
        label_col = "sentiment" if "sentiment" in df.columns else ("label" if "label" in df.columns else None)

        imported_count = 0
        skipped_empty = 0
        skipped_duplicate = 0

        # Ambil ulasan yang sudah ada di database untuk pencegahan duplikat
        existing_keys = set(
            (str(r.nama), str(r.ulasan_asli), str(r.tanggal))
            for r in Review.query.all()
        )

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
                label=label
            ))
            existing_keys.add(row_key)
            imported_count += 1

        if new_reviews:
            db.session.bulk_save_objects(new_reviews)
            db.session.commit()

        flash(
            f"Impor selesai: {imported_count} ulasan berhasil ditambahkan. "
            f"(Dilewati: {skipped_empty} tanpa teks, {skipped_duplicate} duplikat).",
            "success"
        )
    except Exception as e:
        db.session.rollback()
        flash(f"Terjadi kesalahan saat mengunggah CSV: {str(e)}", "danger")

    return redirect(url_for("reviews.index"))


@reviews_bp.route("/reviews/import-referensi", methods=["POST"])
@login_required
@admin_required
def import_referensi():
    """Mengimpor dataset berlabel lengkap (2.142 ulasan) dari file referensi bawaan."""
    ref_excel = os.path.join(current_app.config["BASE_DIR"], "Referensi", "dataset sudah label.xlsx")
    if not os.path.exists(ref_excel):
        flash("File referensi 'dataset sudah label.xlsx' tidak ditemukan.", "danger")
        return redirect(url_for("reviews.index"))

    try:
        df = pd.read_excel(ref_excel)
        df_a = pd.read_csv(os.path.join(current_app.config["BASE_DIR"], "Referensi", "dataset unindra a.csv"))
        a_clean = df_a.dropna(subset=["text"])
        a_keys = set(zip(a_clean["name"].astype(str), a_clean["publishedAtDate"].astype(str)))

        existing_keys = set(
            (str(r.nama), str(r.ulasan_asli), str(r.tanggal))
            for r in Review.query.all()
        )

        new_reviews = []
        imported_count = 0

        for _, row in df.iterrows():
            raw_text = str(row["text"]).strip()
            name_str = str(row["name"]).strip() if pd.notna(row["name"]) else "Anonim"
            date_str = str(row["publishedAtDate"]).strip() if pd.notna(row["publishedAtDate"]) else ""

            row_key = (name_str, raw_text, date_str)
            if row_key in existing_keys:
                continue

            key = (name_str, date_str)
            kampus = "Kampus A" if key in a_keys else "Kampus B"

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
                label=label
            ))
            existing_keys.add(row_key)
            imported_count += 1

        if new_reviews:
            db.session.bulk_save_objects(new_reviews)
            db.session.commit()

        flash(f"Berhasil mengimpor {imported_count} ulasan dari dataset referensi!", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Gagal mengimpor dataset referensi: {str(e)}", "danger")

    return redirect(url_for("reviews.index"))


@reviews_bp.route("/reviews/delete/<int:review_id>", methods=["POST"])
@login_required
@admin_required
def delete_review(review_id):
    rev = Review.query.get_or_404(review_id)
    db.session.delete(rev)
    db.session.commit()
    flash("Data ulasan berhasil dihapus.", "success")
    return redirect(url_for("reviews.index"))


@reviews_bp.route("/reviews/delete-all", methods=["POST"])
@login_required
@admin_required
def delete_all_reviews():
    try:
        # Hapus seluruh hasil klasifikasi dan ulasan
        HasilKlasifikasi.query.delete()
        Review.query.delete()
        Klasifikasi.query.delete()
        db.session.commit()
        flash("Seluruh data ulasan dan riwayat klasifikasi berhasil dihapus.", "info")
    except Exception as e:
        db.session.rollback()
        flash(f"Gagal menghapus seluruh data: {str(e)}", "danger")

    return redirect(url_for("reviews.index"))


# ============================================================
# TOMBOL 1: PROSES DATA (BACKGROUND TASK)
# ============================================================
def _run_proses_data_worker(app, task_id, user_id):
    """Fungsi worker background untuk Tombol 1: Proses Data."""
    with app.app_context():
        try:
            update_task(task_id, current=0, total=100, message="Memulai persiapan data ulasan...", status="running")

            # 1. Ambil seluruh review dari database
            reviews = Review.query.all()
            if not reviews:
                raise ValueError("Tidak ada data ulasan di database. Silakan impor atau unggah CSV terlebih dahulu.")

            total_items = len(reviews)
            update_task(task_id, current=5, total=total_items, message=f"Menjalankan preprocessing 6 tahap pada {total_items} ulasan...")

            # 2. Preprocessing setiap ulasan jika belum memiliki ulasan_bersih
            for idx, rev in enumerate(reviews):
                if not rev.ulasan_bersih or not rev.ulasan_bersih.strip():
                    rev.ulasan_bersih = preprocess_text(rev.ulasan_asli)

                if (idx + 1) % 30 == 0 or idx == total_items - 1:
                    pct = 5 + int(((idx + 1) / total_items) * 75) # 5% s/d 80%
                    update_task(task_id, current=pct, total=100, message=f"Preprocessing teks: {idx + 1}/{total_items} selesai...")

            # Simpan hasil ulasan bersih ke database
            # Reset label_prediksi pada seluruh ulasan (karena run baru dibuat)
            for rev in reviews:
                rev.label_prediksi = None
            db.session.commit()

            # 3. Bentuk DataFrame untuk split stratified 80:20
            update_task(task_id, current=82, total=100, message="Melakukan stratified split 80:20...")
            data_dicts = []
            for r in reviews:
                data_dicts.append({
                    "id": r.id,
                    "ulasan_bersih": r.ulasan_bersih,
                    "label": r.label or "Positif"
                })
            df = pd.DataFrame(data_dicts)

            train_df, test_df = split_data(df, test_size=0.2, seed=42, label_col="label")

            # 4. Buat baris baru di tabel klasifikasi (status = 'data_siap')
            update_task(task_id, current=90, total=100, message="Menyimpan subset data latih & uji ke database...")
            klasifikasi_run = Klasifikasi(
                user_id=user_id,
                rasio_train=0.8,
                seed=42,
                parameter_tfidf="min_df=1, max_df=0.90, max_features=3000",
                status="data_siap"
            )
            db.session.add(klasifikasi_run)
            db.session.flush()

            # 5. Buat entri di hasil_klasifikasi
            hasil_entries = []
            for _, r in train_df.iterrows():
                hasil_entries.append(HasilKlasifikasi(
                    klasifikasi_id=klasifikasi_run.id,
                    review_id=int(r["id"]),
                    subset="train",
                    label_aktual=r["label"],
                    label_prediksi=None
                ))

            for _, r in test_df.iterrows():
                hasil_entries.append(HasilKlasifikasi(
                    klasifikasi_id=klasifikasi_run.id,
                    review_id=int(r["id"]),
                    subset="test",
                    label_aktual=r["label"],
                    label_prediksi=None
                ))

            db.session.bulk_save_objects(hasil_entries)
            db.session.commit()

            # Rangkuman distribusi kelas
            train_dist = train_df["label"].value_counts().to_dict()
            test_dist = test_df["label"].value_counts().to_dict()

            summary = {
                "klasifikasi_id": klasifikasi_run.id,
                "total": total_items,
                "n_train": len(train_df),
                "n_test": len(test_df),
                "train_dist": train_dist,
                "test_dist": test_dist,
            }

            update_task(
                task_id,
                current=100,
                total=100,
                status="completed",
                message="Proses Data selesai! Data siap dilatih.",
                result=summary
            )

        except Exception as e:
            db.session.rollback()
            update_task(task_id, status="error", error=str(e), message=f"Gagal memproses data: {str(e)}")


@reviews_bp.route("/reviews/proses-data", methods=["POST"])
@login_required
@admin_required
def trigger_proses_data():
    """Memulai eksekusi background task Tombol 1: Proses Data."""
    total_reviews = Review.query.count()
    if total_reviews == 0:
        return jsonify({"success": False, "message": "Belum ada data ulasan di database. Silakan impor data terlebih dahulu."}), 400

    task_id = create_task("proses_data")
    app = current_app._get_current_object()
    run_in_background(_run_proses_data_worker, app, task_id, current_user.id)

    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": "Proses data telah dimulai di background."
    })
