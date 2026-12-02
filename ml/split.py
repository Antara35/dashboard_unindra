import pandas as pd
from sklearn.model_selection import train_test_split


def split_data(df: pd.DataFrame, test_size: float = 0.2, seed: int = 42, label_col: str = "label") -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Membagi DataFrame menjadi data latih dan data uji secara stratified 80:20.
    Mengembalikan (train_df, test_df) dengan index asli tetap dipertahankan.
    """
    if label_col not in df.columns and "sentiment" in df.columns:
        label_col = "sentiment"

    if label_col not in df.columns:
        raise ValueError(f"Kolom label '{label_col}' tidak ditemukan di DataFrame.")

    y = df[label_col].astype(str).str.strip()

    try:
        train_df, test_df = train_test_split(
            df,
            test_size=test_size,
            random_state=seed,
            stratify=y
        )
    except ValueError:
        train_df, test_df = train_test_split(
            df,
            test_size=test_size,
            random_state=seed
        )

    return train_df.copy(), test_df.copy()
