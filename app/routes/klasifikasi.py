import os
import time
import json
import random
import pandas as pd
from flask import Blueprint, render_template, request, flash, redirect, url_for, jsonify, current_app
from flask_login import login_required, current_user

from app.models import db, Review, Klasifikasi, HasilKlasifikasi, EvaluasiKelas
from app.decorators import admin_required
from app.services.background_task import create_task, update_task, run_in_background
from app.services.wordcloud_service import generate_wordcloud_image
from ml.train import train_model, save_model, load_model
from ml.predict import predict
from ml.evaluate import evaluate, cross_validate
from ml.split import split_data
from ml.tfidf_terms import top_terms

klasifikasi_bp = Blueprint("klasifikasi", __name__, url_prefix="/klasifikasi")


@klasifikasi_bp.route("/training")
@login_required
@admin_required
def data_training():
    """Halaman Data Training: kartu ringkasan, tombol Latih Model, dan tabel data latih."""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()

    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()

    train_reviews = []
    total_train = 0
    total_reviews = Review.query.count()
    train_dist = {"Positif": 0, "Netral": 0, "Negatif": 0}
    pagination = None

    if latest_run:
        # Query hasil_klasifikasi dengan subset == 'train'
        query = db.session.query(Review, HasilKlasifikasi).\
            join(HasilKlasifikasi, Review.id == HasilKlasifikasi.review_id).\
            filter(HasilKlasifikasi.klasifikasi_id == latest_run.id, HasilKlasifikasi.subset == "train")

        if search:
            query = query.filter(
                (Review.nama.ilike(f"%{search}%")) |
                (Review.ulasan_asli.ilike(f"%{search}%"))
            )

        pagination = query.order_by(Review.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
        train_reviews = pagination.items
        total_train = HasilKlasifikasi.query.filter_by(klasifikasi_id=latest_run.id, subset="train").count()

        # Hitung distribusi per kelas pada data latih
        for row in HasilKlasifikasi.query.filter_by(klasifikasi_id=latest_run.id, subset="train").all():
            lbl = row.label_aktual or "Positif"
            train_dist[lbl] = train_dist.get(lbl, 0) + 1

    ratio_pct = int((total_train / total_reviews * 100)) if total_reviews > 0 else 80

    return render_template(
        "data_training.html",
        latest_run=latest_run,
        train_reviews=train_reviews,
        pagination=pagination,
        search=search,
        total_train=total_train,
        total_reviews=total_reviews,
        ratio_pct=ratio_pct,
        train_dist=train_dist,
    )


@klasifikasi_bp.route("/testing")
@login_required
@admin_required
def data_testing():
    """Halaman Data Testing: menampilkan data uji dan label aktual serta label prediksi jika sudah selesai."""
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()

    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()

    test_reviews = []
    total_test = 0
    total_reviews = Review.query.count()
    test_dist = {"Positif": 0, "Netral": 0, "Negatif": 0}
    pagination = None

    if latest_run:
        query = db.session.query(Review, HasilKlasifikasi).\
            join(HasilKlasifikasi, Review.id == HasilKlasifikasi.review_id).\
            filter(HasilKlasifikasi.klasifikasi_id == latest_run.id, HasilKlasifikasi.subset == "test")

        if search:
            query = query.filter(
                (Review.nama.ilike(f"%{search}%")) |
                (Review.ulasan_asli.ilike(f"%{search}%"))
            )

        pagination = query.order_by(Review.id.asc()).paginate(page=page, per_page=per_page, error_out=False)
        test_reviews = pagination.items
        total_test = HasilKlasifikasi.query.filter_by(klasifikasi_id=latest_run.id, subset="test").count()

        for row in HasilKlasifikasi.query.filter_by(klasifikasi_id=latest_run.id, subset="test").all():
            lbl = row.label_aktual or "Positif"
            test_dist[lbl] = test_dist.get(lbl, 0) + 1

    ratio_pct = int((total_test / total_reviews * 100)) if total_reviews > 0 else 20

    return render_template(
        "data_testing.html",
        latest_run=latest_run,
        test_reviews=test_reviews,
        pagination=pagination,
        search=search,
        total_test=total_test,
        total_reviews=total_reviews,
        ratio_pct=ratio_pct,
        test_dist=test_dist,
    )


@klasifikasi_bp.route("/bagi-ulang-data", methods=["POST"])
@login_required
@admin_required
def bagi_ulang_data():
    """Tombol Bagi Ulang Data (Acak) dengan seed acak baru."""
    reviews = Review.query.all()
    if not reviews:
        flash("Tidak ada data ulasan untuk dibagi.", "warning")
        return redirect(url_for("klasifikasi.data_training"))

    new_seed = random.randint(1, 9999)
    data_dicts = []
    for r in reviews:
        data_dicts.append({
            "id": r.id,
            "ulasan_bersih": r.ulasan_bersih or r.ulasan_asli,
            "label": r.label or "Positif"
        })
    df = pd.DataFrame(data_dicts)

    train_df, test_df = split_data(df, test_size=0.2, seed=new_seed, label_col="label")

    # Buat run baru
    klasifikasi_run = Klasifikasi(
        user_id=current_user.id,
        rasio_train=0.8,
        seed=new_seed,
        parameter_tfidf="min_df=1, max_df=0.90, max_features=3000",
        status="data_siap"
    )
    db.session.add(klasifikasi_run)
    db.session.flush()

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
    # Kosongkan label_prediksi ulasan lama
    for rev in reviews:
        rev.label_prediksi = None
    db.session.commit()

    flash(f"Data berhasil dibagi ulang secara acak (Seed baru: {new_seed}). Status: data_siap.", "success")
    return redirect(url_for("klasifikasi.data_training"))


# ============================================================
# TOMBOL 2: LATIH MODEL (BACKGROUND TASK)
# ============================================================
def _run_latih_model_worker(app, task_id, run_id):
    """Fungsi worker background untuk Tombol 2: Latih Model."""
    with app.app_context():
        try:
            update_task(task_id, current=10, total=100, message="Menyiapkan data latih untuk TF-IDF...", status="running")
            start_time = time.time()

            run_obj = Klasifikasi.query.get(run_id)
            if not run_obj:
                raise ValueError("Data run klasifikasi tidak ditemukan.")

            # Ambil data latih dari database
            rows = db.session.query(Review.ulasan_bersih, Review.label).\
                join(HasilKlasifikasi, Review.id == HasilKlasifikasi.review_id).\
                filter(HasilKlasifikasi.klasifikasi_id == run_id, HasilKlasifikasi.subset == "train").all()

            if not rows:
                raise ValueError("Tidak ada data latih pada run ini.")

            train_df = pd.DataFrame([{
                "ulasan_bersih": r[0] or "",
                "label": r[1] or "Positif"
            } for r in rows])

            update_task(task_id, current=40, total=100, message=f"Melakukan fit TF-IDF pada {len(train_df)} data latih...")
            vectorizer, model = train_model(
                train_df,
                params={"random_state": run_obj.seed},
                text_col="ulasan_bersih",
                label_col="label"
            )

            update_task(task_id, current=80, total=100, message="Melatih model SVM Linear (class_weight='balanced')...")
            train_time = round(time.time() - start_time, 3)

            # Simpan model ke disk
            model_filename = f"model_run_{run_id}.joblib"
            model_path = os.path.join(app.config["MODEL_DIR"], model_filename)
            save_model(vectorizer, model, model_path)

            # Update status di database
            run_obj.status = "model_terlatih"
            run_obj.waktu_latih = train_time
            run_obj.model_file = model_filename
            db.session.commit()

            n_features = len(vectorizer.get_feature_names_out())
            summary = {
                "n_features": n_features,
                "train_time": train_time,
                "n_train": len(train_df),
                "model_file": model_filename,
            }

            update_task(
                task_id,
                current=100,
                total=100,
                status="completed",
                message=f"Model SVM berhasil dilatih dalam {train_time} detik ({n_features} fitur).",
                result=summary
            )

        except Exception as e:
            db.session.rollback()
            update_task(task_id, status="error", error=str(e), message=f"Gagal melatih model: {str(e)}")


@klasifikasi_bp.route("/latih-model", methods=["POST"])
@login_required
@admin_required
def trigger_latih_model():
    """Memulai eksekusi background task Tombol 2: Latih Model."""
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    if not latest_run:
        return jsonify({"success": False, "message": "Belum ada data yang siap. Jalankan Proses Data di menu Data Ulasan terlebih dahulu."}), 400

    if latest_run.status not in ["data_siap", "model_terlatih", "selesai"]:
        return jsonify({"success": False, "message": "Status data belum siap untuk dilatih."}), 400

    task_id = create_task("latih_model")
    app = current_app._get_current_object()
    run_in_background(_run_latih_model_worker, app, task_id, latest_run.id)

    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": "Pelatihan model telah dimulai di background."
    })


@klasifikasi_bp.route("/proses")
@login_required
@admin_required
def proses():
    """Halaman Proses Klasifikasi: timeline 3 status dan Tombol Mulai Klasifikasi."""
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    return render_template("proses.html", latest_run=latest_run)


# ============================================================
# TOMBOL 3: MULAI KLASIFIKASI (BACKGROUND TASK)
# ============================================================
def _run_mulai_klasifikasi_worker(app, task_id, run_id):
    """Fungsi worker background untuk Tombol 3: Mulai Klasifikasi."""
    with app.app_context():
        try:
            update_task(task_id, current=5, total=100, message="Memuat model dan vectorizer terlatih...", status="running")
            run_obj = Klasifikasi.query.get(run_id)
            if not run_obj or not run_obj.model_file:
                raise ValueError("Model belum dilatih. Silakan jalankan Latih Model terlebih dahulu.")

            model_path = os.path.join(app.config["MODEL_DIR"], run_obj.model_file)
            if not os.path.exists(model_path):
                raise ValueError(f"File model '{run_obj.model_file}' tidak ditemukan di server.")

            vectorizer, model = load_model(model_path)

            # 1. Ambil data uji
            update_task(task_id, current=20, total=100, message="Memprediksi data uji (429 ulasan)...")
            test_rows = db.session.query(Review, HasilKlasifikasi).\
                join(HasilKlasifikasi, Review.id == HasilKlasifikasi.review_id).\
                filter(HasilKlasifikasi.klasifikasi_id == run_id, HasilKlasifikasi.subset == "test").all()

            if not test_rows:
                raise ValueError("Data uji tidak ditemukan.")

            test_texts = [r[0].ulasan_bersih or r[0].ulasan_asli for r in test_rows]
            test_actuals = [r[1].label_aktual or "Positif" for r in test_rows]

            df_test_temp = pd.DataFrame({"ulasan_bersih": test_texts})
            y_pred_test = predict(vectorizer, model, df_test_temp, text_col="ulasan_bersih")

            # Update hasil_klasifikasi untuk data test
            for (rev, hk), pred in zip(test_rows, y_pred_test):
                hk.label_prediksi = str(pred)

            # 2. Hitung metrik evaluasi pada data uji
            update_task(task_id, current=45, total=100, message="Menghitung metrik evaluasi & confusion matrix...")
            eval_metrics = evaluate(test_actuals, y_pred_test)

            run_obj.accuracy = eval_metrics["accuracy"]
            run_obj.macro_precision = eval_metrics["macro_precision"]
            run_obj.macro_recall = eval_metrics["macro_recall"]
            run_obj.macro_f1 = eval_metrics["macro_f1"]
            run_obj.confusion_matrix_json = json.dumps(eval_metrics["confusion_matrix"])

            # Simpan evaluasi_kelas
            EvaluasiKelas.query.filter_by(klasifikasi_id=run_id).delete()
            for pc in eval_metrics["per_class"]:
                db.session.add(EvaluasiKelas(
                    klasifikasi_id=run_id,
                    kelas=pc["kelas"],
                    precision=pc["precision"],
                    recall=pc["recall"],
                    f1=pc["f1"],
                    support=pc["support"]
                ))

            # 3. 10-Fold Cross Validation via Pipeline (fit per fold)
            update_task(task_id, current=65, total=100, message="Menjalankan 10-Fold Stratified Cross Validation...")
            all_reviews = Review.query.all()
            df_all = pd.DataFrame([{
                "ulasan_bersih": r.ulasan_bersih or r.ulasan_asli,
                "label": r.label or "Positif"
            } for r in all_reviews])

            cv_res = cross_validate(df_all, k=10, seed=run_obj.seed, text_col="ulasan_bersih", label_col="label")
            run_obj.cv_accuracy = cv_res["average"]["accuracy"]

            # 4. Prediksi seluruh ulasan untuk konsumsi Dashboard (reviews.label_prediksi)
            update_task(task_id, current=85, total=100, message="Memprediksi seluruh ulasan untuk Dashboard (SVM)...")
            all_texts_df = pd.DataFrame({"ulasan_bersih": [r.ulasan_bersih or r.ulasan_asli for r in all_reviews]})
            all_preds = predict(vectorizer, model, all_texts_df, text_col="ulasan_bersih")

            for rev, p_label in zip(all_reviews, all_preds):
                rev.label_prediksi = str(p_label)

            # 5. Generate Word Cloud gambar PNG untuk Dashboard
            update_task(task_id, current=92, total=100, message="Membuat Word Cloud sentimen positif & negatif...")
            pos_texts = [r.ulasan_bersih for r in all_reviews if r.label_prediksi == "Positif" and r.ulasan_bersih]
            neg_texts = [r.ulasan_bersih for r in all_reviews if r.label_prediksi == "Negatif" and r.ulasan_bersih]

            wc_pos_path = os.path.join(app.config["WORDCLOUD_DIR"], "wordcloud_positif.png")
            wc_neg_path = os.path.join(app.config["WORDCLOUD_DIR"], "wordcloud_negatif.png")

            generate_wordcloud_image(pos_texts, "positif", wc_pos_path)
            generate_wordcloud_image(neg_texts, "negatif", wc_neg_path)

            # 6. Set status klasifikasi selesai
            run_obj.status = "selesai"
            db.session.commit()

            summary = {
                "accuracy": eval_metrics["accuracy"],
                "macro_f1": eval_metrics["macro_f1"],
                "cv_accuracy": cv_res["average"]["accuracy"],
                "redirect_url": "/klasifikasi/hasil"
            }

            update_task(
                task_id,
                current=100,
                total=100,
                status="completed",
                message="Klasifikasi selesai! Mengarahkan ke Hasil Klasifikasi...",
                result=summary
            )

        except Exception as e:
            db.session.rollback()
            update_task(task_id, status="error", error=str(e), message=f"Gagal menyelesaikan klasifikasi: {str(e)}")


@klasifikasi_bp.route("/mulai-klasifikasi", methods=["POST"])
@login_required
@admin_required
def trigger_mulai_klasifikasi():
    """Memulai eksekusi background task Tombol 3: Mulai Klasifikasi."""
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    if not latest_run or latest_run.status not in ["model_terlatih", "selesai"]:
        return jsonify({
            "success": False,
            "message": "Model belum dilatih. Silakan jalankan Latih Model di menu Data Training terlebih dahulu."
        }), 400

    task_id = create_task("mulai_klasifikasi")
    app = current_app._get_current_object()
    run_in_background(_run_mulai_klasifikasi_worker, app, task_id, latest_run.id)

    return jsonify({
        "success": True,
        "task_id": task_id,
        "message": "Proses klasifikasi telah dimulai di background."
    })


@klasifikasi_bp.route("/hasil")
@login_required
@admin_required
def hasil():
    """Halaman Hasil Klasifikasi: kartu metrik, confusion matrix, evaluasi kelas, dan tabel prediksi."""
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    if not latest_run or latest_run.status != "selesai":
        flash("Proses klasifikasi belum selesai. Silakan jalankan proses pada menu Klasifikasi.", "warning")
        return redirect(url_for("klasifikasi.proses"))

    evaluasi_list = EvaluasiKelas.query.filter_by(klasifikasi_id=latest_run.id).all()
    cm_matrix = json.loads(latest_run.confusion_matrix_json) if latest_run.confusion_matrix_json else [[0,0,0],[0,0,0],[0,0,0]]

    # Ambil 5 kata TF-IDF teratas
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
                print("Error loading top terms:", e)

    # Prediksi data uji untuk tabel
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    search = request.args.get("search", "").strip()

    query = db.session.query(Review, HasilKlasifikasi).\
        join(HasilKlasifikasi, Review.id == HasilKlasifikasi.review_id).\
        filter(HasilKlasifikasi.klasifikasi_id == latest_run.id, HasilKlasifikasi.subset == "test")

    if search:
        query = query.filter(
            (Review.nama.ilike(f"%{search}%")) |
            (Review.ulasan_asli.ilike(f"%{search}%"))
        )

    pagination = query.order_by(Review.id.asc()).paginate(page=page, per_page=per_page, error_out=False)

    return render_template(
        "hasil.html",
        latest_run=latest_run,
        evaluasi_list=evaluasi_list,
        cm_matrix=cm_matrix,
        top5_terms=top5_terms,
        test_predictions=pagination.items,
        pagination=pagination,
        search=search,
    )
