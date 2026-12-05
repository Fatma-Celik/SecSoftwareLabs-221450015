"""Is Paketi 10: sentetik DLP belgeleriyle Random Forest egitimi.

Calistirma (proje kokunde):
    python -m src.ml_model

Degerlendirmede ayni template_id'ye ait belgeler iki kumeye dagitilmaz.
Model yalnizca ozellik cikariminin sayisal sutunlarini gorur; belge metni,
filename, label, template_id ve scenario_type model girdisi degildir.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, precision_score, recall_score, f1_score
from sklearn.model_selection import GroupShuffleSplit

from src.features import FEATURE_NAMES, build_feature_matrix, extract_features
from src.models import Document
from src.parser import parse_file

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LABELS_PATH = PROJECT_ROOT / "data" / "labels.csv"
DEFAULT_DOCUMENTS_DIR = PROJECT_ROOT / "data" / "documents"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "output" / "dlp_random_forest.joblib"
DEFAULT_REPORT_PATH = PROJECT_ROOT / "output" / "ml_egitim_sonuclari.json"
LABELS = ("SAFE", "SENSITIVE")
REQUIRED_COLUMNS = ("filename", "label", "template_id", "scenario_type")


@dataclass
class TrainingResult:
    """Model, ayrilmis test kumeleri ve degerlendirme sonuclari."""

    model: RandomForestClassifier
    metrics: dict[str, float]
    confusion_matrix: list[list[int]]
    train_size: int
    test_size: int
    train_template_ids: tuple[str, ...]
    test_template_ids: tuple[str, ...]
    test_filenames: tuple[str, ...]
    test_labels: tuple[str, ...]
    test_predictions: tuple[str, ...]


def load_labeled_documents(
    labels_path: str | Path = DEFAULT_LABELS_PATH,
    documents_dir: str | Path = DEFAULT_DOCUMENTS_DIR,
) -> tuple[list[Document], list[str], list[str]]:
    """Etiketlerin sirasi korunarak dosyalari Zuhal'in parser'i ile okur.

    Model etiketlerini dosya adina gore eslestirir; dosya siralamasina
    veya etiket tablosundaki ozellik sayilarina guvenmez.
    """
    labels_path = Path(labels_path)
    documents_dir = Path(documents_dir)
    frame = pd.read_csv(labels_path, dtype=str, keep_default_na=False)
    missing = set(REQUIRED_COLUMNS).difference(frame.columns)
    if missing:
        raise ValueError("Eksik labels.csv sutunlari: " + ", ".join(sorted(missing)))
    if frame.empty:
        raise ValueError("labels.csv bos olamaz.")
    if frame["filename"].duplicated().any():
        raise ValueError("labels.csv icinde tekrarlanan filename var.")

    documents: list[Document] = []
    labels: list[str] = []
    groups: list[str] = []
    for row in frame.itertuples(index=False):
        # Ek sutunlara bagimli kalmamak icin satira adiyla erisiyoruz.
        # itertuples() varsayilan olarak alan adlarini korur.
        filename = row.filename
        label = row.label
        template_id = row.template_id
        if not filename or filename in (".", "..") or "/" in filename or "\\" in filename:
            raise ValueError("Gecersiz dosya adi: yalnizca dosya adi kullanilmali.")
        if label not in LABELS:
            raise ValueError(f"Gecersiz belge etiketi: {label!r}. Beklenen: SAFE/SENSITIVE.")
        if not template_id.strip():
            raise ValueError("template_id bos olamaz.")
        path = documents_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Etiketli dokuman bulunamadi: {filename}")
        documents.append(parse_file(path))
        labels.append(label)
        groups.append(template_id)
    return documents, labels, groups


def split_by_template(
    labels: list[str],
    template_ids: list[str],
    *,
    test_size: float = 0.20,
    random_state: int = 42,
) -> tuple[list[int], list[int]]:
    """Ayni sablondan uretilen dokumanlari train/test arasinda bolmez."""
    if not 0 < test_size < 1:
        raise ValueError("test_size sifir ile bir arasinda olmali.")
    if len(labels) != len(template_ids) or len(labels) < 4:
        raise ValueError("Etiket ve sablon listeleri ayni uzunlukta ve yeterli olmali.")
    if set(labels) != set(LABELS):
        raise ValueError("Egitim verisi hem SAFE hem SENSITIVE icermeli.")
    if len(set(template_ids)) < 2:
        raise ValueError("En az iki farkli template_id gerekli.")

    splitter = GroupShuffleSplit(n_splits=1, test_size=test_size, random_state=random_state)
    train_idx, test_idx = next(splitter.split(X=[0] * len(labels), y=labels, groups=template_ids))
    train_idx, test_idx = train_idx.tolist(), test_idx.tolist()
    if set(labels[i] for i in train_idx) != set(LABELS) or set(labels[i] for i in test_idx) != set(LABELS):
        raise ValueError(
            "Bu sablon bazli ayirimda iki sinif da bulunmuyor; "
            "random_state veya test_size degerini degistirin."
        )
    return train_idx, test_idx


def train_and_evaluate(
    labels_path: str | Path = DEFAULT_LABELS_PATH,
    documents_dir: str | Path = DEFAULT_DOCUMENTS_DIR,
    *,
    test_size: float = 0.20,
    random_state: int = 42,
    n_estimators: int = 100,
) -> TrainingResult:
    """Etiketli dokumanlari egitir, hic gorulmeyen sablonlarda test eder."""
    if not isinstance(n_estimators, int) or isinstance(n_estimators, bool) or n_estimators < 1:
        raise ValueError("n_estimators pozitif bir tam sayi olmali.")

    documents, labels, groups = load_labeled_documents(labels_path, documents_dir)
    train_idx, test_idx = split_by_template(
        labels, groups, test_size=test_size, random_state=random_state
    )
    features = build_feature_matrix(documents)
    y = pd.Series(labels, dtype="string")

    model = RandomForestClassifier(
        n_estimators=n_estimators,
        random_state=random_state,
        class_weight="balanced",
        n_jobs=1,
    )
    model.fit(features.iloc[train_idx], y.iloc[train_idx])
    predictions = model.predict(features.iloc[test_idx]).tolist()
    actual = y.iloc[test_idx].tolist()
    metrics = {
        "accuracy": float(accuracy_score(actual, predictions)),
        "precision": float(precision_score(actual, predictions, pos_label="SENSITIVE", zero_division=0)),
        "recall": float(recall_score(actual, predictions, pos_label="SENSITIVE", zero_division=0)),
        "f1": float(f1_score(actual, predictions, pos_label="SENSITIVE", zero_division=0)),
    }
    matrix = confusion_matrix(actual, predictions, labels=LABELS).tolist()
    return TrainingResult(
        model=model,
        metrics=metrics,
        confusion_matrix=matrix,
        train_size=len(train_idx),
        test_size=len(test_idx),
        train_template_ids=tuple(sorted({groups[i] for i in train_idx})),
        test_template_ids=tuple(sorted({groups[i] for i in test_idx})),
        test_filenames=tuple(documents[i].filename for i in test_idx),
        test_labels=tuple(actual),
        test_predictions=tuple(predictions),
    )


def predict_document(model: RandomForestClassifier, document: Document) -> str:
    """Yeni bir belge icin SAFE veya SENSITIVE tahmini dondurur."""
    values = extract_features(document)
    frame = pd.DataFrame([values], columns=FEATURE_NAMES)
    prediction = str(model.predict(frame)[0])
    if prediction not in LABELS:
        raise ValueError("Modelin bilinmeyen tahmin etiketi var.")
    return prediction


def save_training_result(
    result: TrainingResult,
    model_path: str | Path = DEFAULT_MODEL_PATH,
    report_path: str | Path = DEFAULT_REPORT_PATH,
) -> None:
    """Modeli ve etiket/sablon bazli test ozetini output/ icine kaydeder.

    joblib dosyasi Python serilestirmesidir: yalnizca kendi olusturdugunuz,
    guvenilir model dosyalarini yukleyin.
    """
    model_path, report_path = Path(model_path), Path(report_path)
    model_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": result.model, "features": list(FEATURE_NAMES)}, model_path)
    report = {
        "model": "RandomForestClassifier",
        "dataset": "Zuhal'in sentetik DLP veri seti",
        "train_size": result.train_size,
        "test_size": result.test_size,
        "train_template_ids": list(result.train_template_ids),
        "test_template_ids": list(result.test_template_ids),
        "positive_label": "SENSITIVE",
        "confusion_matrix_labels": list(LABELS),
        "confusion_matrix": result.confusion_matrix,
        "metrics": result.metrics,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_model(model_path: str | Path = DEFAULT_MODEL_PATH) -> RandomForestClassifier:
    """Yalnizca yerel, guvenilir joblib dosyalarini yukleyin."""
    payload = joblib.load(model_path)
    if not isinstance(payload, dict) or payload.get("features") != list(FEATURE_NAMES):
        raise ValueError("Model dosyasinin ozellik semasi uyumsuz.")
    model = payload.get("model")
    if not isinstance(model, RandomForestClassifier):
        raise ValueError("Model dosyasi beklenen RandomForest tipinde degil.")
    return model


def main() -> None:
    parser = argparse.ArgumentParser(description="DLP Random Forest modeli egit ve degerlendir")
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS_PATH)
    parser.add_argument("--documents", type=Path, default=DEFAULT_DOCUMENTS_DIR)
    parser.add_argument("--test-size", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--trees", type=int, default=100)
    parser.add_argument("--model-output", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--report-output", type=Path, default=DEFAULT_REPORT_PATH)
    args = parser.parse_args()
    result = train_and_evaluate(
        args.labels, args.documents,
        test_size=args.test_size, random_state=args.seed, n_estimators=args.trees,
    )
    save_training_result(result, args.model_output, args.report_output)
    print(f"Egitim: {result.train_size} | Test: {result.test_size}")
    print("Train/test sablonlari ortak mi?:", bool(set(result.train_template_ids) & set(result.test_template_ids)))
    for name, value in result.metrics.items():
        print(f"{name}: {value:.4f}")
    print("Karisiklik matrisi [SAFE, SENSITIVE]:", result.confusion_matrix)
    print("Model kaydedildi:", args.model_output)
    print("Rapor kaydedildi:", args.report_output)
    print("Not: Sonuclar sentetik veri setine aittir; gercek dunyadaki basariyi kanitlamaz.")


if __name__ == "__main__":
    main()
