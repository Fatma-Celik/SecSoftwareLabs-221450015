"""UNSW-NB15 eğitim ve test CSV dosyalarını güvenli biçimde okur."""
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent.parent / "datasets"
TRAIN_FILE = DATA_DIR / "UNSW_NB15_training-set.csv"
TEST_FILE = DATA_DIR / "UNSW_NB15_testing-set.csv"
REQUIRED = {"id", "label", "attack_cat", "proto", "service", "state"}


def load_dataset(path: Path) -> pd.DataFrame:
    """CSV'yi okur; boş dosyayı, eksik sütunu ve hatalı etiketi reddeder."""
    if not path.is_file():
        raise FileNotFoundError(f"Veri dosyası bulunamadı: {path}")

    try:
        df = pd.read_csv(path)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        raise ValueError(f"CSV okunamadı: {error}") from error

    if df.empty:
        raise ValueError("CSV dosyası boş.")

    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(f"Eksik sütunlar: {', '.join(sorted(missing))}")

    labels = pd.to_numeric(df["label"], errors="coerce")
    if labels.isna().any() or not labels.isin([0, 1]).all():
        raise ValueError("label sütununda yalnızca 0 veya 1 olmalıdır.")

    df["label"] = labels.astype(int)
    return df


def load_training_data() -> pd.DataFrame:
    """Önceki üç haftanın ekranlarının kullandığı eğitim verisi."""
    return load_dataset(TRAIN_FILE)


def load_testing_data() -> pd.DataFrame:
    """Modelin yalnızca nihai değerlendirmesi için ayrılmış veri."""
    return load_dataset(TEST_FILE)