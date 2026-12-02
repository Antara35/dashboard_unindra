import os
import joblib
import pandas as pd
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


def train_model(
    train_df: pd.DataFrame,
    params: dict = None,
    text_col: str = "ulasan_bersih",
    label_col: str = "label"
) -> tuple[TfidfVectorizer, SVC]:
    """
    Melatih model SVM:
    1. TF-IDF di-fit HANYA pada data latih (train_df).
    2. SVM (kernel linear, class_weight balanced) dilatih dengan fitur TF-IDF data latih.
    Mengembalikan (vectorizer, model).
    """
    p = {**DEFAULT_PARAMS, **(params or {})}

    if text_col not in train_df.columns and "final_text" in train_df.columns:
        text_col = "final_text"

    if label_col not in train_df.columns and "sentiment" in train_df.columns:
        label_col = "sentiment"

    X_train_raw = train_df[text_col].astype(str)
    y_train = train_df[label_col].astype(str).str.strip()

    vectorizer = TfidfVectorizer(
        min_df=p["min_df"],
        max_df=p["max_df"],
        max_features=p["max_features"]
    )
    X_train_tfidf = vectorizer.fit_transform(X_train_raw)

    model = SVC(
        kernel=p["kernel"],
        class_weight=p["class_weight"],
        random_state=p["random_state"]
    )
    model.fit(X_train_tfidf, y_train)

    return vectorizer, model


def save_model(vectorizer: TfidfVectorizer, model: SVC, filepath: str = "ml/model_svm.joblib") -> str:
    """Menyimpan vectorizer dan model ke file joblib/pkl."""
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    artifacts = {
        "vectorizer": vectorizer,
        "model": model
    }
    joblib.dump(artifacts, filepath)
    return filepath


def load_model(filepath: str = "ml/model_svm.joblib") -> tuple[TfidfVectorizer, SVC]:
    """Memuat vectorizer dan model dari file joblib/pkl."""
    artifacts = joblib.load(filepath)
    return artifacts["vectorizer"], artifacts["model"]
