import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import SVC

DEFAULT_PARAMS = {
    "min_df": 1,
    "max_df": 0.90,
    "max_features": 3000,
    "kernel": "linear",
    "class_weight": "balanced",
    "random_state": 42,
}


def evaluate(y_true, y_pred, class_names: list[str] = None) -> dict:
    """
    Menghitung metrik evaluasi model (Accuracy, Macro Precision, Recall, F1, Confusion Matrix, dan metrik per kelas).
    """
    if class_names is None:
        class_names = ["Negatif", "Netral", "Positif"]

    y_true_clean = [str(x).strip() for x in y_true]
    y_pred_clean = [str(x).strip() for x in y_pred]

    cm = confusion_matrix(y_true_clean, y_pred_clean, labels=class_names)
    per_class = []

    for i, cls in enumerate(class_names):
        TP = int(cm[i, i])
        FP = int(cm[:, i].sum() - TP)
        FN = int(cm[i, :].sum() - TP)
        TN = int(cm.sum() - TP - FP - FN)
        support = int(cm[i, :].sum())

        prec = TP / (TP + FP) if (TP + FP) > 0 else 0.0
        rec = TP / (TP + FN) if (TP + FN) > 0 else 0.0
        f1 = (2 * prec * rec) / (prec + rec) if (prec + rec) > 0 else 0.0

        per_class.append({
            "kelas": str(cls),
            "TP": TP,
            "FP": FP,
            "FN": FN,
            "TN": TN,
            "support": support,
            "precision": round(prec, 4),
            "recall": round(rec, 4),
            "f1": round(f1, 4),
        })

    accuracy = float(accuracy_score(y_true_clean, y_pred_clean))
    macro_precision = float(precision_score(y_true_clean, y_pred_clean, labels=class_names, average="macro", zero_division=0))
    macro_recall = float(recall_score(y_true_clean, y_pred_clean, labels=class_names, average="macro", zero_division=0))
    macro_f1 = float(f1_score(y_true_clean, y_pred_clean, labels=class_names, average="macro", zero_division=0))

    return {
        "confusion_matrix": cm.tolist(),
        "accuracy": round(accuracy, 4),
        "macro_precision": round(macro_precision, 4),
        "macro_recall": round(macro_recall, 4),
        "macro_f1": round(macro_f1, 4),
        "per_class": per_class,
        "class_names": class_names,
    }


def cross_validate(
    df: pd.DataFrame,
    params: dict = None,
    k: int = 10,
    seed: int = 42,
    text_col: str = "ulasan_bersih",
    label_col: str = "label"
) -> dict:
    """
    Menjalankan k-Fold Stratified Cross Validation.
    Sesuai PRD v2: TF-IDF HANYA di-fit pada data latih di setiap fold menggunakan Pipeline (bebas data leakage).
    """
    p = {**DEFAULT_PARAMS, **(params or {})}

    if text_col not in df.columns and "final_text" in df.columns:
        text_col = "final_text"

    if label_col not in df.columns and "sentiment" in df.columns:
        label_col = "sentiment"

    X = df[text_col].astype(str)
    y = df[label_col].astype(str).str.strip()

    skf = StratifiedKFold(n_splits=k, shuffle=True, random_state=seed)
    fold_results = []

    for fold_num, (train_idx, test_idx) in enumerate(skf.split(X, y), 1):
        # Pipeline: TF-IDF di-fit HANYA pada data latih fold ini
        pipe = Pipeline([
            ("tfidf", TfidfVectorizer(
                min_df=p["min_df"],
                max_df=p["max_df"],
                max_features=p["max_features"]
            )),
            ("svm", SVC(
                kernel=p["kernel"],
                class_weight=p["class_weight"],
                random_state=seed
            ))
        ])

        X_train_fold = X.iloc[train_idx]
        y_train_fold = y.iloc[train_idx]
        X_test_fold = X.iloc[test_idx]
        y_test_fold = y.iloc[test_idx]

        pipe.fit(X_train_fold, y_train_fold)
        y_pred_fold = pipe.predict(X_test_fold)

        acc = accuracy_score(y_test_fold, y_pred_fold)
        prec = precision_score(y_test_fold, y_pred_fold, average="macro", zero_division=0)
        rec = recall_score(y_test_fold, y_pred_fold, average="macro", zero_division=0)
        f1 = f1_score(y_test_fold, y_pred_fold, average="macro", zero_division=0)

        fold_results.append({
            "fold": fold_num,
            "accuracy": round(float(acc), 4),
            "precision": round(float(prec), 4),
            "recall": round(float(rec), 4),
            "f1": round(float(f1), 4),
        })

    df_folds = pd.DataFrame(fold_results)
    avg_summary = {
        "accuracy": round(float(df_folds["accuracy"].mean()), 4),
        "precision": round(float(df_folds["precision"].mean()), 4),
        "recall": round(float(df_folds["recall"].mean()), 4),
        "f1": round(float(df_folds["f1"].mean()), 4),
    }

    return {
        "folds": fold_results,
        "average": avg_summary
    }
