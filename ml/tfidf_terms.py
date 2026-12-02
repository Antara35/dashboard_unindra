import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer


def top_terms(
    vectorizer: TfidfVectorizer,
    df: pd.DataFrame,
    text_col: str = "ulasan_bersih",
    n: int = 20
) -> list[dict]:
    """
    Mengekstrak N kata dengan rata-rata bobot TF-IDF tertinggi dari korpus teks.
    Mengembalikan daftar dictionary [{'kata': str, 'bobot': float}, ...].
    """
    if text_col not in df.columns and "final_text" in df.columns:
        text_col = "final_text"

    feature_names = vectorizer.get_feature_names_out()
    texts = df[text_col].astype(str)
    X_tfidf = vectorizer.transform(texts)

    mean_weights = np.asarray(X_tfidf.mean(axis=0)).ravel()
    top_indices = mean_weights.argsort()[::-1][:n]

    top_features = []
    for idx in top_indices:
        top_features.append({
            "kata": str(feature_names[idx]),
            "bobot": round(float(mean_weights[idx]), 4)
        })

    return top_features
