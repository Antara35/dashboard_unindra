import re
import emoji
import pandas as pd
from Sastrawi.StopWordRemover.StopWordRemoverFactory import StopWordRemoverFactory
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory

# Kamus Normalisasi Kata Gaul, Typo, Singkatan
normalisasi = {
    # --- Kata negasi ---
    "gk": "tidak",
    "gak": "tidak",
    "ga": "tidak",
    "g": "tidak",
    "nggak": "tidak",
    "ngak": "tidak",
    "ndak": "tidak",
    "kagak": "tidak",
    "tdk": "tidak",
    "enggak": "tidak",

    # --- Kata ganti & sapaan ---
    "sy": "saya",
    "gw": "saya",
    "gue": "saya",
    "aku": "saya",
    "yg": "yang",
    "org": "orang",
    "pd": "pada",

    # --- Kata hubung & preposisi ---
    "tp": "tapi",
    "tpi": "tapi",
    "dr": "dari",
    "dgn": "dengan",
    "dn": "dan",
    "krn": "karena",
    "karna": "karena",
    "utk": "untuk",
    "tuk": "untuk",
    "kl": "kalau",
    "kalo": "kalau",
    "klo": "kalau",
    "kyk": "seperti",
    "ky": "seperti",
    "kayak": "seperti",

    # --- Kata keterangan waktu & lainnya ---
    "udah": "sudah",
    "udh": "sudah",
    "sdh": "sudah",
    "blm": "belum",
    "belom": "belum",
    "skrg": "sekarang",
    "skrang": "sekarang",
    "sampe": "sampai",
    "ampe": "sampai",
    "lsg": "langsung",
    "lg": "lagi",
    "jg": "juga",
    "jd": "jadi",
    "tsb": "tersebut",
    "dpt": "dapat",
    "bs": "bisa",
    "bkn": "bukan",
    "mksd": "maksud",
    "byk": "banyak",
    "bnyak": "banyak",
    "pling": "paling",
    "tetep": "tetap",
    "liat": "lihat",
    "disini": "di sini",
    "disana": "di sana",
    "disitu": "di situ",
    "km": "kamu",
    "kmu": "kamu",
    "sm": "sama",
    "samaa": "sama",
    "trs": "terus",
    "trus": "terus",

    # --- Kata informal / gaul ---
    "banget": "sangat",
    "bgt": "sangat",
    "gacor": "mantap",
    "jos": "mantap",
    "bener": "benar",
    "bner": "benar",
    "emang": "memang",
    "gimana": "bagaimana",
    "gmna": "bagaimana",
    "gitu": "begitu",
    "gtu": "begitu",
    "gini": "begini",
    "gni": "begini",
    "nih": "ini",
    "tuh": "itu",
    "doang": "saja",
    "aja": "saja",
    "aj": "saja",
    "pokoknya": "pokoknya",
    "pkknya": "pokoknya",
    "sklinya": "sekalinya",
    "tadinya": "tadi",
    "sih": "",
    "deh": "",
    "dong": "",

    # --- Kata dengan typo umum di data ---
    "fasiltas": "fasilitas",
    "fasilitass": "fasilitas",
    "usalan": "usulan",
    "tpilet": "toilet",
    "kweren": "keren",
    "rekomen": "rekomendasi",
    "rekomend": "rekomendasi",
    "ok": "oke",
    "umazing": "luar biasa",

    # --- Kata Inggris yang perlu diterjemahkan ---
    "better": "lebih baik",
    "pride": "kebanggaan",
    "good": "bagus",
    "gòod": "bagus",
    "great": "bagus",
    "nice": "bagus",
    "best": "terbaik",
    "awesome": "luar biasa",
    "excellent": "sangat baik",
    "love": "suka",
    "recommended": "direkomendasikan",
    "recommend": "rekomendasi",
    "cheap": "murah",
    "expensive": "mahal",

    # --- Suffix -nya yang terpisah ---
    "nya": "",
}

# Daftar kata yang TIDAK boleh di-stem (protected words)
protected_words = {
    # Makna berubah setelah stemming
    "terjangkau", "pelayanan", "lingkungan", "pendidikan", "pengembangan",
    "pembelajaran", "pengajar", "pembimbing", "pengalaman", "kenyamanan",
    "keamanan", "kebersihan", "kesempatan", "berkesempatan", "memberatkan",
    "merupakan", "menuju", "rekomendasi",

    # Kata sifat penting
    "berkualitas", "berprestasi", "berpengalaman", "berkompeten", "berwawasan",
    "menyenangkan", "memuaskan", "mengesankan", "menginspirasi", "mengagumkan",
    "terbaik", "terpercaya", "terlengkap", "terfavorit", "nyaman", "bersih",
    "aman", "lengkap", "ramah", "profesional", "kompeten", "informatif", "responsif",

    # Istilah kampus
    "mahasiswa", "perkuliahan", "akademik", "administrasi", "universitas",
    "kampus", "fakultas", "prodi", "jurusan", "informatika",

    # Nama khusus
    "unindra", "indraprasta", "pgri", "upbk",

    # Singkatan
    "ukt", "spp", "ac", "lab", "wifi",

    # Kata asing
    "premium", "master", "excellent", "recommended", "recommendation"
}

# Inisialisasi Stopword Remover & Stemmer
_stopword_factory = StopWordRemoverFactory()
_stopwords = set(_stopword_factory.get_stop_words())
_stemmer_factory = StemmerFactory()
_stemmer = _stemmer_factory.create_stemmer()


def cleaning(text: str) -> str:
    """Membersihkan URL, emoji, angka, tanda baca, dan spasi berlebih."""
    text = str(text)
    text = re.sub(r'http\S+|www\S+', '', text)
    text = emoji.replace_emoji(text, '')
    text = re.sub(r'\d+', '', text)
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text


def case_folding(text: str) -> str:
    """Mengubah seluruh huruf menjadi huruf kecil."""
    return text.lower()


def tokenization(text: str) -> list[str]:
    """Memecah teks menjadi token kata."""
    return text.split()


def normalize_repeated_chars(word: str) -> str:
    """Mengubah huruf yang berulang berurutan menjadi 1 karakter."""
    if word in normalisasi:
        return word
    return re.sub(r'(.)\1+', r'\1', word)


def normalization(tokens: list[str]) -> list[str]:
    """Normalisasi token menggunakan kamus dan reduksi huruf berulang."""
    tokens = [normalize_repeated_chars(word) for word in tokens]
    hasil = [normalisasi.get(word, word) for word in tokens]
    return [word for word in hasil if word != ""]


def stopword_removal(tokens: list[str]) -> list[str]:
    """Menghapus stopwords bahasa Indonesia."""
    return [word for word in tokens if word not in _stopwords]


def stemming(tokens: list[str]) -> list[str]:
    """Melakukan stemming Sastrawi dengan pengecualian protected words."""
    hasil = []
    for word in tokens:
        if word in protected_words:
            hasil.append(word)
        else:
            hasil.append(_stemmer.stem(word))
    return hasil


def preprocess_text(text: str) -> str:
    """Menjalankan pipeline preprocessing lengkap 6 tahap pada satu string ulasan."""
    if not text or not str(text).strip():
        return ""
    c = cleaning(text)
    cf = case_folding(c)
    tokens = tokenization(cf)
    norm = normalization(tokens)
    sw = stopword_removal(norm)
    st = stemming(sw)
    return " ".join(st)


def preprocess_df(df: pd.DataFrame, text_col='ulasan_asli', target_col='ulasan_bersih', progress_callback=None) -> pd.DataFrame:
    """
    Menjalankan preprocessing pada seluruh baris DataFrame.
    Mendukung progress_callback(current, total) untuk progress bar.
    """
    df_res = df.copy()
    if text_col not in df_res.columns and 'text' in df_res.columns:
        text_col = 'text'

    results = []
    total = len(df_res)
    for idx, val in enumerate(df_res[text_col]):
        clean_val = preprocess_text(val)
        results.append(clean_val)
        if progress_callback and (idx % 20 == 0 or idx == total - 1):
            progress_callback(idx + 1, total)

    df_res[target_col] = results
    return df_res
