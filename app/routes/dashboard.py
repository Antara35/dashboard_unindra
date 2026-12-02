import os
from collections import defaultdict
from datetime import datetime
import pandas as pd
from flask import Blueprint, render_template, request, current_app
from flask_login import login_required
from sqlalchemy import func

from app.models import db, Review, Klasifikasi
from ml.train import load_model
from ml.tfidf_terms import top_terms

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@dashboard_bp.route("/dashboard")
@login_required
def index():
    latest_run = Klasifikasi.query.order_by(Klasifikasi.id.desc()).first()
    has_results = latest_run is not None and latest_run.status == "selesai"

    # Filter parameters
    kampus_filter = request.args.get("kampus", "")
    sentiment_filter = request.args.get("sentiment", "")
    stars_filter = request.args.get("stars", "")
    start_date = request.args.get("start_date", "")
    end_date = request.args.get("end_date", "")

    if not has_results:
        total_raw = Review.query.count()
        return render_template(
            "dashboard.html",
            has_results=False,
            latest_run=latest_run,
            total_raw=total_raw,
            kampus_filter=kampus_filter,
            sentiment_filter=sentiment_filter,
            stars_filter=stars_filter,
            start_date=start_date,
            end_date=end_date,
        )

    # Base query: Sesuai PRD v2, SELURUH GRAFIK SENTIMEN MENGGUNAKAN Review.label_prediksi (SVM)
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

    # 1. KPI Cards
    if total_reviews > 0:
        avg_stars = round(sum(r.rating for r in reviews) / total_reviews, 2)
    else:
        avg_stars = 0.0

    count_positif = sum(1 for r in reviews if r.label_prediksi == "Positif")
    count_netral = sum(1 for r in reviews if r.label_prediksi == "Netral")
    count_negatif = sum(1 for r in reviews if r.label_prediksi == "Negatif")

    # 2. Donut Chart Data: Distribusi Sentimen
    sentiment_chart_data = {
        "labels": ["Positif", "Netral", "Negatif"],
        "counts": [count_positif, count_netral, count_negatif],
    }

    # 3. Donut Chart Data: Distribusi Rating Bintang (1 - 5)
    stars_counts = [0, 0, 0, 0, 0] # Bintang 1, 2, 3, 4, 5
    for r in reviews:
        if 1 <= r.rating <= 5:
            stars_counts[r.rating - 1] += 1

    stars_chart_data = {
        "labels": ["Bintang 1", "Bintang 2", "Bintang 3", "Bintang 4", "Bintang 5"],
        "counts": stars_counts,
    }

    # 4. Line Chart: Tren Review dari Waktu ke Waktu
    trend_dict = defaultdict(int)
    for r in reviews:
        if r.tanggal:
            try:
                # Format ISO 2026-06-26T... -> ambil YYYY-MM
                month_key = r.tanggal[:7]
                trend_dict[month_key] += 1
            except Exception:
                pass

    sorted_trend_keys = sorted(trend_dict.keys())
    trend_labels = sorted_trend_keys[-20:] # 20 periode terakhir
    trend_counts = [trend_dict[k] for k in trend_labels]

    # 5. Bar Chart: 5 Kata dengan Bobot Tertinggi (sesuai arahan user)
    top5_terms = []
    if latest_run.model_file:
        model_path = os.path.join(current_app.config["MODEL_DIR"], latest_run.model_file)
        if os.path.exists(model_path):
            try:
                vec, _ = load_model(model_path)
                df_curr = pd.DataFrame({"ulasan_bersih": [r.ulasan_bersih or r.ulasan_asli for r in reviews if r.ulasan_bersih or r.ulasan_asli]})
                if not df_curr.empty:
                    top5_terms = top_terms(vec, df_curr, text_col="ulasan_bersih", n=5)
            except Exception as e:
                print("Error calculating top terms for dashboard:", e)

    bar_labels = [t["kata"] for t in top5_terms]
    bar_weights = [t["bobot"] for t in top5_terms]

    # 6. Tabel Ulasan Negatif & Ulasan Terbaru
    neg_reviews = [r for r in reviews if r.label_prediksi == "Negatif"]
    neg_reviews.sort(key=lambda x: x.tanggal or "", reverse=True)
    table_negatif = neg_reviews[:20]

    all_sorted = list(reviews)
    all_sorted.sort(key=lambda x: x.tanggal or "", reverse=True)
    table_terbaru = all_sorted[:20]

    return render_template(
        "dashboard.html",
        has_results=True,
        latest_run=latest_run,
        total_reviews=total_reviews,
        avg_stars=avg_stars,
        count_positif=count_positif,
        count_netral=count_netral,
        count_negatif=count_negatif,
        sentiment_chart_data=sentiment_chart_data,
        stars_chart_data=stars_chart_data,
        trend_labels=trend_labels,
        trend_counts=trend_counts,
        bar_labels=bar_labels,
        bar_weights=bar_weights,
        table_negatif=table_negatif,
        table_terbaru=table_terbaru,
        kampus_filter=kampus_filter,
        sentiment_filter=sentiment_filter,
        stars_filter=stars_filter,
        start_date=start_date,
        end_date=end_date,
    )
