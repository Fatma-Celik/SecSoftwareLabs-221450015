"""Is Paketi 11: kural tabanli DLP ve Random Forest karsilastirmasi.

Iki yontem *ayni*, template_id'ye gore ayrilmis test belgelerinde
olculur. Kural tarafinda ALLOW -> SAFE; REVIEW/QUARANTINE -> SENSITIVE
eslemesi kullanilir. Bu esleme bir DLP politikasi tercihidir.

Calistirma:
    python -m src.compare

Ham dokuman metinleri veya hassas eslesmeler rapora yazilmaz.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path

from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, precision_score, recall_score

from src.ml_model import (
    DEFAULT_DOCUMENTS_DIR,
    DEFAULT_LABELS_PATH,
    LABELS,
    load_labeled_documents,
    train_and_evaluate,
)
from src.scoring import assess_document

DEFAULT_COMPARISON_REPORT_PATH = Path(__file__).resolve().parent.parent / "output" / "karsilastirma_sonuclari.json"
DECISIONS = ("ALLOW", "REVIEW", "QUARANTINE")


@dataclass(frozen=True)
class ComparisonResult:
    """Test kumesi uzerindeki kural ve ML sonuclarinin ozeti."""

    train_size: int
    test_size: int
    train_template_ids: tuple[str, ...]
    test_template_ids: tuple[str, ...]
    class_counts: dict[str, int]
    rule_metrics: dict[str, float]
    ml_metrics: dict[str, float]
    rule_confusion_matrix: list[list[int]]
    ml_confusion_matrix: list[list[int]]
    rule_decision_counts: dict[str, int]
    disagreement_count: int


def decision_to_label(decision: str) -> str:
    """DLP aksiyonunu iki sinifli egitim etiketiyle karsilastirir."""
    if decision == "ALLOW":
        return "SAFE"
    if decision in ("REVIEW", "QUARANTINE"):
        return "SENSITIVE"
    raise ValueError(f"Bilinmeyen DLP karari: {decision!r}")


def calculate_metrics(
    expected: list[str] | tuple[str, ...],
    predicted: list[str] | tuple[str, ...],
) -> tuple[dict[str, float], list[list[int]]]:
    """Pozitif sinif SENSITIVE; karisiklik matrisi [SAFE, SENSITIVE]."""
    if not expected or len(expected) != len(predicted):
        raise ValueError("Etiket listeleri bos olamaz ve uzunluklari esit olmali.")
    if not set(expected).issubset(LABELS) or not set(predicted).issubset(LABELS):
        raise ValueError("Etiketler yalnizca SAFE veya SENSITIVE olmali.")

    values = {
        "accuracy": float(accuracy_score(expected, predicted)),
        "precision": float(precision_score(expected, predicted, pos_label="SENSITIVE", zero_division=0)),
        "recall": float(recall_score(expected, predicted, pos_label="SENSITIVE", zero_division=0)),
        "f1": float(f1_score(expected, predicted, pos_label="SENSITIVE", zero_division=0)),
    }
    matrix = confusion_matrix(expected, predicted, labels=LABELS).tolist()
    return values, matrix


def compare_methods(
    labels_path: str | Path = DEFAULT_LABELS_PATH,
    documents_dir: str | Path = DEFAULT_DOCUMENTS_DIR,
    *,
    test_size: float = 0.20,
    random_state: int = 42,
    n_estimators: int = 100,
) -> ComparisonResult:
    """ML ve kurallari ayni test dosyalarinda degerlendirir.

    ML modeli yalnizca egitim sablonlarini gorur. Kural motoru egitim
    gerektirmez ve test belgelerinde mevcut sabit politikayla calisir.
    """
    training = train_and_evaluate(
        labels_path,
        documents_dir,
        test_size=test_size,
        random_state=random_state,
        n_estimators=n_estimators,
    )
    documents, _labels, _groups = load_labeled_documents(labels_path, documents_dir)
    documents_by_name = {document.filename: document for document in documents}
    rule_predictions: list[str] = []
    decisions: Counter[str] = Counter()

    for filename in training.test_filenames:
        result = assess_document(documents_by_name[filename])
        decisions[result.decision] += 1
        rule_predictions.append(decision_to_label(result.decision))

    expected = training.test_labels
    ml_predictions = training.test_predictions
    rule_metrics, rule_matrix = calculate_metrics(expected, rule_predictions)
    ml_metrics, ml_matrix = calculate_metrics(expected, ml_predictions)

    return ComparisonResult(
        train_size=training.train_size,
        test_size=training.test_size,
        train_template_ids=training.train_template_ids,
        test_template_ids=training.test_template_ids,
        class_counts={label: expected.count(label) for label in LABELS},
        rule_metrics=rule_metrics,
        ml_metrics=ml_metrics,
        rule_confusion_matrix=rule_matrix,
        ml_confusion_matrix=ml_matrix,
        rule_decision_counts={decision: decisions[decision] for decision in DECISIONS},
        disagreement_count=sum(a != b for a, b in zip(rule_predictions, ml_predictions)),
    )


def save_comparison_report(
    result: ComparisonResult,
    report_path: str | Path = DEFAULT_COMPARISON_REPORT_PATH,
) -> None:
    """Yalnizca sayisal ozetleri JSON olarak kaydeder."""
    path = Path(report_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "dataset": "Sentetik DLP veri seti",
        "positive_label": "SENSITIVE",
        "confusion_matrix_labels": list(LABELS),
        "rule_label_mapping": {"ALLOW": "SAFE", "REVIEW": "SENSITIVE", "QUARANTINE": "SENSITIVE"},
        "note": "Test sablonlari egitimden ayridir; bulgular sentetik veriye ozgudur.",
        **asdict(result),
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="DLP Rule-Based ve ML sonuc karsilastirmasi")
    parser.add_argument("--labels", type=Path, default=DEFAULT_LABELS_PATH)
    parser.add_argument("--documents", type=Path, default=DEFAULT_DOCUMENTS_DIR)
    parser.add_argument("--test-size", type=float, default=0.20)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--trees", type=int, default=100)
    parser.add_argument("--report-output", type=Path, default=DEFAULT_COMPARISON_REPORT_PATH)
    args = parser.parse_args()

    result = compare_methods(
        args.labels,
        args.documents,
        test_size=args.test_size,
        random_state=args.seed,
        n_estimators=args.trees,
    )
    save_comparison_report(result, args.report_output)
    print(f"Egitim: {result.train_size} | Ortak test: {result.test_size}")
    print("Ortak train/test sablonlari var mi?:", bool(set(result.train_template_ids) & set(result.test_template_ids)))
    print("Test etiket sayilari:", result.class_counts)
    print("Kural tabanli karar sayilari:", result.rule_decision_counts)
    print("Kural-ML farkli tahmin sayisi:", result.disagreement_count)
    for method_name, metrics, matrix in (
        ("Rule-Based", result.rule_metrics, result.rule_confusion_matrix),
        ("ML", result.ml_metrics, result.ml_confusion_matrix),
    ):
        print(f"{method_name} metrikleri:")
        for name, value in metrics.items():
            print(f"  {name}: {value:.4f}")
        print(f"  Karisiklik matrisi [SAFE, SENSITIVE]: {matrix}")
    print("Karsilastirma raporu kaydedildi:", args.report_output)
    print("Not: Sonuclar yalnizca bu sentetik veri seti ve secilen karar eslemesi icin gecerlidir.")


if __name__ == "__main__":
    main()
