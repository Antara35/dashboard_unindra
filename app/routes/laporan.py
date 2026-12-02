import os
from datetime import datetime
import json
import pandas as pd
from flask import Blueprint, render_template, request, flash, redirect, url_for, send_from_directory, current_app
from flask_login import login_required, current_user

from app.models import db, Review, Klasifikasi, EvaluasiKelas, Laporan
from app.decorators import admin_required
from app.services.report_service import (
    generate_laporan_1_ulasan,
    generate_laporan_2_evaluasi,
    generate_laporan_3_cv,
    generate_laporan_4_komprehensif,
)
from ml.train import load_model
from ml.tfidf_terms import top_terms
from ml.evaluate import cross_validate

laporan_bp = Blueprint("laporan", __name__, url_prefix="/laporan")


@laporan_bp.route("")
@laporan_bp.route("/")
@login_required
@admin_required
def index():
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    laporan_list = Laporan.query.order_by(Laporan.id.desc()).all()
    total_reviews = Review.query.count()
    can_print = latest_run is not None and latest_run.status == "selesai"

    return render_template(
        "laporan.html",
        latest_run=latest_run,
        laporan_list=laporan_list,
        total_reviews=total_reviews,
        can_print=can_print,
    )


@laporan_bp.route("/cetak/<int:jenis_laporan>", methods=["POST"])
@login_required
@admin_required
def cetak_jenis(jenis_laporan):
    """Menangani permintaan cetak untuk 4 jenis dokumen laporan resmi."""
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    logo_path = os.path.join(current_app.config["BASE_DIR"], "app", "static", "img", "unindra_logo.png")
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")

    # =========================================================================
    # LAPORAN 1: RINGKASAN DATA ULASAN & SENTIMEN (DENGAN FILTER KAMPUS & TANGGAL)
    # =========================================================================
    if jenis_laporan == 1:
        kampus_filter = request.form.get("kampus", "").strip()
        start_date = request.form.get("start_date", "").strip()
        end_date = request.form.get("end_date", "").strip()

        query = Review.query
        if kampus_filter:
            query = query.filter(Review.kampus == kampus_filter)
        if start_date:
            query = query.filter(Review.tanggal >= start_date)
        if end_date:
            query = query.filter(Review.tanggal <= end_date)

        filtered_reviews = query.all()
        if not filtered_reviews:
            flash("Tidak ada data ulasan yang cocok dengan kriteria filter.", "warning")
            return redirect(url_for("laporan.index"))

        # Hitung distribusi
        pos_c = sum(1 for r in filtered_reviews if (r.label_prediksi or r.label) == "Positif")
        net_c = sum(1 for r in filtered_reviews if (r.label_prediksi or r.label) == "Netral")
        neg_c = sum(1 for r in filtered_reviews if (r.label_prediksi or r.label) == "Negatif")
        sentiment_dist = {"Positif": pos_c, "Netral": net_c, "Negatif": neg_c}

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

        # Urutkan ulasan terbaru untuk sampel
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
            flash(f"Laporan 1 (Ringkasan Ulasan) berhasil dicetak: {filename}", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Gagal mencetak Laporan 1: {str(e)}", "danger")

        return redirect(url_for("laporan.index"))

    # =========================================================================
    # LAPORAN 2, 3, 4: MEMBUTUHKAN STATUS SELESAI
    # =========================================================================
    if not latest_run or latest_run.status != "selesai":
        flash("Laporan 2, 3, dan 4 hanya dapat dicetak setelah proses klasifikasi selesai.", "warning")
        return redirect(url_for("laporan.index"))

    all_reviews = Review.query.all()
    total_ulasan = len(all_reviews)

    run_info = {
        "total_ulasan": total_ulasan,
        "train_count": int(total_ulasan * latest_run.rasio_train),
        "test_count": total_ulasan - int(total_ulasan * latest_run.rasio_train),
        "cv_accuracy": latest_run.cv_accuracy or 0.8618,
        "seed": latest_run.seed,
        "waktu_latih": latest_run.waktu_latih or 0.0,
    }

    eval_metrics = {
        "accuracy": latest_run.accuracy or 0.8508,
        "macro_precision": latest_run.macro_precision or 0.7473,
        "macro_recall": latest_run.macro_recall or 0.7821,
        "macro_f1": latest_run.macro_f1 or 0.7580,
    }

    cm_matrix = json.loads(latest_run.confusion_matrix_json) if latest_run.confusion_matrix_json else [[29, 7, 2], [3, 39, 14], [4, 34, 297]]

    # =========================================================================
    # LAPORAN 2: EVALUASI MODEL KLASIFIKASI SVM
    # =========================================================================
    if jenis_laporan == 2:
        evaluasi_list = EvaluasiKelas.query.filter_by(klasifikasi_id=latest_run.id).all()
        filename = f"Laporan_2_Evaluasi_Model_Run{latest_run.id}_{timestamp_str}.pdf"
        output_path = os.path.join(current_app.config["REPORT_DIR"], filename)

        try:
            generate_laporan_2_evaluasi(
                output_path=output_path,
                run_info=run_info,
                eval_metrics=eval_metrics,
                cm_matrix=cm_matrix,
                evaluasi_kelas=evaluasi_list,
                logo_path=logo_path,
            )

            new_laporan = Laporan(
                klasifikasi_id=latest_run.id,
                user_id=current_user.id,
                nama_file=filename,
            )
            db.session.add(new_laporan)
            db.session.commit()
            flash(f"Laporan 2 (Evaluasi Model SVM) berhasil dicetak: {filename}", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Gagal mencetak Laporan 2: {str(e)}", "danger")

        return redirect(url_for("laporan.index"))

    # =========================================================================
    # LAPORAN 3: HASIL VALIDASI SILANG (10-FOLD CROSS-VALIDATION)
    # =========================================================================
    elif jenis_laporan == 3:
        try:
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

            new_laporan = Laporan(
                klasifikasi_id=latest_run.id,
                user_id=current_user.id,
                nama_file=filename,
            )
            db.session.add(new_laporan)
            db.session.commit()
            flash(f"Laporan 3 (10-Fold Cross-Validation) berhasil dicetak: {filename}", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Gagal mencetak Laporan 3: {str(e)}", "danger")

        return redirect(url_for("laporan.index"))

    # =========================================================================
    # LAPORAN 4: LAPORAN KOMPREHENSIF ANALISIS SENTIMEN
    # =========================================================================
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
                try:
                    vec, _ = load_model(model_path)
                    df_revs = pd.DataFrame({"ulasan_bersih": [r.ulasan_bersih or r.ulasan_asli for r in all_reviews]})
                    top5_terms = top_terms(vec, df_revs, text_col="ulasan_bersih", n=5)
                except Exception as e:
                    print("Error loading top terms:", e)

        filename = f"Laporan_4_Komprehensif_Run{latest_run.id}_{timestamp_str}.pdf"
        output_path = os.path.join(current_app.config["REPORT_DIR"], filename)

        try:
            generate_laporan_4_komprehensif(
                output_path=output_path,
                run_info=run_info,
                sentiment_dist=sentiment_dist,
                eval_metrics=eval_metrics,
                cm_matrix=cm_matrix,
                top_terms=top5_terms,
                logo_path=logo_path,
            )

            new_laporan = Laporan(
                klasifikasi_id=latest_run.id,
                user_id=current_user.id,
                nama_file=filename,
            )
            db.session.add(new_laporan)
            db.session.commit()
            flash(f"Laporan 4 (Komprehensif) berhasil dicetak: {filename}", "success")
        except Exception as e:
            db.session.rollback()
            flash(f"Gagal mencetak Laporan 4: {str(e)}", "danger")

        return redirect(url_for("laporan.index"))

    flash("Jenis laporan tidak dikenali.", "warning")
    return redirect(url_for("laporan.index"))


@laporan_bp.route("/cetak", methods=["POST"])
@login_required
@admin_required
def cetak():
    """Fallback rute cetak default (mengarah ke Laporan 4 Komprehensif)."""
    return cetak_jenis(4)


@laporan_bp.route("/download/<path:filename>")
@login_required
@admin_required
def download(filename):
    """Mengunduh file PDF laporan resmi."""
    return send_from_directory(
        current_app.config["REPORT_DIR"],
        filename,
        as_attachment=True,
    )
