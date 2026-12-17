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

from src.features import FEATURE_NAMES, extract_features
from src.ml_model import (
    DEFAULT_DOCUMENTS_DIR,
    DEFAULT_LABELS_PATH,
    LABELS,
    load_labeled_documents,
    predict_document,
    train_and_evaluate,
)
from src.models import Document
from src.scoring import assess_document

DEFAULT_COMPARISON_REPORT_PATH = Path(__file__).resolve().parent.parent / "output" / "karsilastirma_sonuclari.json"
DECISIONS = ("ALLOW", "REVIEW", "QUARANTINE")

# Tek e-posta içeren DLP örneği. Markdown bağlantısı kullanılmaz: orada
# görünür adres ve mailto: hedefi ayrı eşleşmeler olarak sayılabilir.
DISAGREEMENT_EXAMPLE_TEXT = "Toplantı notları. İletişim: ali@ornek.com"
WITHOUT_EMAIL_EXAMPLE_TEXT = "Toplantı notları. İletişim: e-posta bilgisi mevcut"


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
    supplemental_example: dict[str, object]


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



def evaluate_disagreement_example(model) -> dict[str, object]:
    """Eğitim/test dışında ayrı bir sentetik örneği iki yöntemle karşılaştırır.

    Çıktıda e-posta adresi veya belge metni bulunmaz. Özellik önemleri
    Random Forest'ın GENEL ölçütüdür; tek belgenin kesin nedenini göstermez.
    """
    text = DISAGREEMENT_EXAMPLE_TEXT
    document = Document(
        filename="toplanti_notlari_ornegi.txt",
        file_type="txt",
        text=text,
        size=len(text.encode("utf-8")),
    )
    rule_result = assess_document(document)
    rule_label = decision_to_label(rule_result.decision)
    ml_label = predict_document(model, document)
    features = extract_features(document)

    ranked = sorted(
        zip(FEATURE_NAMES, model.feature_importances_),
        key=lambda item: (-float(item[1]), item[0]),
    )
    global_importances = {name: float(value) for name, value in ranked}

    without_email_text = WITHOUT_EMAIL_EXAMPLE_TEXT
    without_email_document = Document(
        filename="toplanti_notlari_epostasiz.txt",
        file_type="txt",
        text=without_email_text,
        size=len(without_email_text.encode("utf-8")),
    )
    return {
        "example_id": "toplanti_notlari_tek_eposta",
        "evaluation_scope": "held_out_manual_example_outside_standard_test_set",
        "rule_score": rule_result.risk_score,
        "rule_risk_level": rule_result.risk_level,
        "rule_decision": rule_result.decision,
        "rule_label": rule_label,
        "ml_prediction": ml_label,
        "disagreement": rule_label != ml_label,
        "observed_features": {
            "email_count": int(features["email_count"]),
            "finding_type_count": int(features["finding_type_count"]),
        },
        "global_feature_importance": {
            "finding_type_count": global_importances["finding_type_count"],
            "email_count": global_importances["email_count"],
        },
        "top_global_features": [
            {"feature": name, "importance": float(value)} for name, value in ranked[:5]
        ],
        "no_email_version_ml_prediction": predict_document(model, without_email_document),
        "interpretation": (
            "E-posta ve bulunan veri turu sayisi model girdisinde etkili olabilir. "
            "Ozellik onemi tum model icin hesaplanir ve bu ornegin kesin "
            "nedenini veya tek basina nedenselligi kanitlamaz."
        ),
    }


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
        supplemental_example=evaluate_disagreement_example(training.model),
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
        "note": (
            f"Test sablonlari egitimden ayridir. Ek farkli karar ornegi {result.test_size} test "
            "belgesinden ayridir; metriklere veya disagreement_count'a dahil degildir."
        ),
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
    print(f"Kural-ML farkli tahmin sayisi ({result.test_size} test belgesinde):", result.disagreement_count)
    example = result.supplemental_example
    print(f"Ek farkli tahmin ornegi ({result.test_size} test belgesinden ayri):")
    print(f"  Kural: {example['rule_score']}/100, {example['rule_risk_level']}, "
          f"{example['rule_decision']} -> {example['rule_label']}")
    print(f"  ML: {example['ml_prediction']} | farkli mi?: {example['disagreement']}")
    print("  Kayitli ornek ozellikleri:", example["observed_features"])
    print("  Genel model onemleri:", example["global_feature_importance"])
    print("  E-postasiz versiyonda ML:", example["no_email_version_ml_prediction"])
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
