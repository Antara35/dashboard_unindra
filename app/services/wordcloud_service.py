import os
import random
from collections import Counter
import matplotlib
matplotlib.use("Agg")  # Mode headless server
import matplotlib.pyplot as plt
import numpy as np


def generate_wordcloud_image(texts: list[str], sentiment: str, output_path: str, max_words: int = 50) -> str:
    """
    Menghasilkan visualisasi Word Cloud dalam bentuk gambar PNG menggunakan Matplotlib & Pillow.
    Palet warna disesuaikan dengan jenis sentimen:
    - Positif: Nuansa Hijau, Teal, Ungu, Emas (segar & produktif)
    - Negatif: Nuansa Merah, Marun, Oranye, Biru Tua (kritis & tegas)
    """
    os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    # Gabungkan seluruh kata dari ulasan bersih
    all_words = []
    for text in texts:
        if text and str(text).strip():
            words = str(text).split()
            # Filter kata-kata yang terlalu pendek atau tidak bermakna
            filtered = [w for w in words if len(w) > 2 and w not in ["yang", "dan", "untuk", "dari", "ini", "itu"]]
            all_words.extend(filtered)

    if not all_words:
        all_words = ["unindra", "kampus", "kuliah"]

    word_counts = Counter(all_words).most_common(max_words)

    # Skema warna
    if sentiment.lower() == "positif":
        colors = ["#16a34a", "#059669", "#7c3aed", "#2563eb", "#ca8a04", "#0891b2", "#15803d", "#4338ca"]
        title_text = "Word Cloud Sentimen Positif"
    else:
        colors = ["#dc2626", "#b91c1c", "#ea580c", "#1e3a8a", "#991b1b", "#c2410c", "#475569", "#0284c7"]
        title_text = "Word Cloud Sentimen Negatif"

    fig, ax = plt.subplots(figsize=(6, 5), dpi=150)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")
    ax.axis("off")

    if not word_counts:
        ax.text(0.5, 0.5, "Tidak ada data ulasan", ha="center", va="center", fontsize=14, color="#94a3b8")
    else:
        max_freq = word_counts[0][1]
        min_freq = word_counts[-1][1] if len(word_counts) > 1 else 1

        # Tempatkan kata-kata dalam tata letak spiral sederhana
        placed_boxes = []
        n_words = len(word_counts)

        for i, (word, count) in enumerate(word_counts):
            # Normalisasi ukuran font antara 12 dan 36
            if max_freq == min_freq:
                font_size = 22
            else:
                norm = (count - min_freq) / (max_freq - min_freq + 1e-5)
                font_size = 12 + int(norm * 24)

            # Hitung posisi menggunakan spiral Archimedes
            color = random.choice(colors)
            angle = i * 2.4
            radius = 0.08 + (i / n_words) * 0.38
            x = 0.5 + radius * np.cos(angle)
            y = 0.5 + radius * np.sin(angle) * 0.85

            # Jaga agar tetap dalam batas kanvas (0.08 - 0.92)
            x = max(0.12, min(0.88, x))
            y = max(0.12, min(0.88, y))

            rotation = 0 if random.random() > 0.15 else 90

            ax.text(
                x, y, word,
                fontsize=font_size,
                fontweight="bold" if font_size > 18 else "normal",
                color=color,
                ha="center",
                va="center",
                rotation=rotation,
                alpha=0.9
            )

    plt.tight_layout()
    fig.savefig(output_path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor(), edgecolor="none")
    plt.close(fig)

    return output_path
