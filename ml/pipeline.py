import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder

from ml.train import build_vectorizer, train_svm
from ml.evaluate import evaluate_predictions, run_10fold_cross_validation, get_top_tfidf_features
from ml.preprocessing import preprocess_text


def run_pipeline(df, test_size=0.2, seed=42, text_col="final_text", label_col="sentiment"):
    """
    Menjalankan seluruh pipeline ML:
    1. Validasi & encoding data
    2. Split stratified train/test
    3. Ekstraksi fitur TF-IDF
    4. Pelatihan model SVM (kernel linear, balanced class_weight)
    5. Pengujian & evaluasi performa (akurasi, presisi, recall, F1, confusion matrix)
    6. 10-fold cross validation
    7. Ekstraksi 20 kata TF-IDF teratas

    Mengembalikan dictionary lengkap hasil eksekusi.
    """
    df_clean = df.copy()

    # Pastikan teks ulasan bersih tersedia
    if text_col not in df_clean.columns:
        if "text" in df_clean.columns:
            df_clean[text_col] = df_clean["text"].apply(preprocess_text)
        else:
            raise ValueError(f"Kolom '{text_col}' atau 'text' tidak ditemukan dalam DataFrame.")

    df_clean = df_clean.dropna(subset=[text_col, label_col])
    df_clean[text_col] = df_clean[text_col].astype(str)
    df_clean[label_col] = df_clean[label_col].astype(str).str.strip()

    # Encoding label
    le = LabelEncoder()
    # Pastikan urutan label konsisten ['Negatif', 'Netral', 'Positif'] jika memungkinkan
    possible_classes = ["Negatif", "Netral", "Positif"]
    unique_labels = sorted(df_clean[label_col].unique())
    if set(unique_labels) == set(possible_classes):
        le.fit(possible_classes)
    else:
        le.fit(unique_labels)

    y = le.transform(df_clean[label_col])
    X = df_clean[text_col]
    indices = df_clean.index.values

    # Stratified Split 80:20
    try:
        X_train_raw, X_test_raw, y_train, y_test, idx_train, idx_test = train_test_split(
            X, y, indices,
            test_size=test_size,
            random_state=seed,
            stratify=y
        )
    except ValueError:
        X_train_raw, X_test_raw, y_train, y_test, idx_train, idx_test = train_test_split(
            X, y, indices,
            test_size=test_size,
            random_state=seed
        )

    # TF-IDF Vectorizer
    vectorizer = build_vectorizer(min_df=1, max_df=0.90, max_features=3000)
    X_train_tfidf = vectorizer.fit_transform(X_train_raw)
    X_test_tfidf = vectorizer.transform(X_test_raw)

    # Latih SVM
    model = train_svm(X_train_tfidf, y_train, kernel="linear", class_weight="balanced", random_state=seed)

    # Prediksi Data Uji
    y_pred = model.predict(X_test_tfidf)
    class_names = list(le.classes_)

    # Evaluasi
    metrik = evaluate_predictions(y_test, y_pred, class_names=class_names)

    # 10-Fold Cross Validation pada seluruh dataset
    X_all_tfidf = vectorizer.fit_transform(X)
    cv_metrics = run_10fold_cross_validation(X_all_tfidf, y, n_splits=10, random_state=seed)

    # 20 Kata dengan Bobot TF-IDF Tertinggi
    top_tfidf = get_top_tfidf_features(vectorizer, X_all_tfidf, top_n=20)

    # Siapkan output prediksi
    y_pred_labels = [class_names[p] for p in y_pred]
    y_test_labels = [class_names[t] for t in y_test]

    return {
        "split": {
            "train_indices": idx_train.tolist(),
            "test_indices": idx_test.tolist(),
            "X_train_raw": X_train_raw.tolist(),
            "X_test_raw": X_test_raw.tolist(),
            "y_train": y_train.tolist(),
            "y_test": y_test.tolist(),
            "n_train": len(X_train_raw),
            "n_test": len(X_test_raw),
        },
        "model": model,
        "vectorizer": vectorizer,
        "label_encoder": le,
        "prediksi": {
            "y_pred": y_pred.tolist(),
            "y_pred_labels": y_pred_labels,
            "y_test_labels": y_test_labels,
            "is_correct": [p == t for p, t in zip(y_pred, y_test)],
        },
        "metrik": metrik,
        "confusion_matrix": metrik["confusion_matrix"],
        "cv_metrics": cv_metrics,
        "top_tfidf": top_tfidf,
    }
