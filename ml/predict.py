import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import SVC


def predict(
    vectorizer: TfidfVectorizer,
    model: SVC,
    df: pd.DataFrame,
    text_col: str = "ulasan_bersih"
) -> np.ndarray:
    """
    Melakukan prediksi sentimen untuk DataFrame ulasan menggunakan model dan vectorizer yang sudah dilatih.
    Mengembalikan array string label prediksi (e.g. ['Positif', 'Netral', ...]).
    """
    if text_col not in df.columns and "final_text" in df.columns:
        text_col = "final_text"

    texts = df[text_col].astype(str)
    X_tfidf = vectorizer.transform(texts)
    predictions = model.predict(X_tfidf)
    return predictions
