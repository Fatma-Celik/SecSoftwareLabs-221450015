"""Is Paketi 11: ayni sablon bazli test kumesinde Rule-Based / ML karsilastirmasi."""

import json
from pathlib import Path

import pytest

from src.compare import (
    DECISIONS,
    calculate_metrics,
    compare_methods,
    decision_to_label,
    save_comparison_report,
)
from src.ml_model import train_and_evaluate

ROOT = Path(__file__).resolve().parents[1]
LABELS_PATH = ROOT / "data" / "labels.csv"
DOCUMENTS_DIR = ROOT / "data" / "documents"


@pytest.fixture(scope="module")
def comparison():
    return compare_methods(LABELS_PATH, DOCUMENTS_DIR, n_estimators=40)


def test_allow_safe_etiketine_cevrilir():
    assert decision_to_label("ALLOW") == "SAFE"


@pytest.mark.parametrize("decision", ["REVIEW", "QUARANTINE"])
def test_diger_kararlar_sensitive_etiketine_cevrilir(decision):
    assert decision_to_label(decision) == "SENSITIVE"


def test_bilinmeyen_karar_reddedilir():
    with pytest.raises(ValueError, match="Bilinmeyen"):
        decision_to_label("UNKNOWN")


def test_metrikler_bilinen_etiketler_uzerinde_dogru():
    metrics, matrix = calculate_metrics(
        ["SAFE", "SAFE", "SENSITIVE", "SENSITIVE"],
        ["SAFE", "SENSITIVE", "SAFE", "SENSITIVE"],
    )
    assert matrix == [[1, 1], [1, 1]]
    assert metrics == {"accuracy": 0.5, "precision": 0.5, "recall": 0.5, "f1": 0.5}


def test_bos_dizi_olamaz():
    with pytest.raises(ValueError, match="bos olamaz"):
        calculate_metrics([], [])


def test_dizi_uzunluklari_esit_olmali():
    with pytest.raises(ValueError, match="uzunluklari esit"):
        calculate_metrics(["SAFE"], ["SAFE", "SENSITIVE"])


def test_bilinmeyen_etiket_reddedilir():
    with pytest.raises(ValueError, match="yalnizca SAFE"):
        calculate_metrics(["SAFE", "UNKNOWN"], ["SAFE", "SENSITIVE"])


def test_pozitif_tahmin_yoksa_sifira_bolme_olmaz():
    metrics, matrix = calculate_metrics(["SAFE", "SENSITIVE"], ["SAFE", "SAFE"])
    assert matrix == [[1, 0], [1, 0]]
    assert metrics["precision"] == metrics["recall"] == metrics["f1"] == 0.0


def test_ortak_test_belgeleri_kullanilir(comparison):
    assert comparison.train_size + comparison.test_size == 650
    assert comparison.test_size == 140
    assert comparison.class_counts == {"SAFE": 114, "SENSITIVE": 26}
    assert not set(comparison.train_template_ids) & set(comparison.test_template_ids)


def test_kural_ve_ml_metrikleri_tutarlidir(comparison):
    for metrics, matrix in (
        (comparison.rule_metrics, comparison.rule_confusion_matrix),
        (comparison.ml_metrics, comparison.ml_confusion_matrix),
    ):
        assert set(metrics) == {"accuracy", "precision", "recall", "f1"}
        assert all(0 <= value <= 1 for value in metrics.values())
        assert len(matrix) == 2 and all(len(row) == 2 for row in matrix)
        assert sum(map(sum, matrix)) == comparison.test_size


def test_karar_sayilari_toplami_test_sayisidir(comparison):
    assert set(comparison.rule_decision_counts) == set(DECISIONS)
    assert sum(comparison.rule_decision_counts.values()) == comparison.test_size
    assert 0 <= comparison.disagreement_count <= comparison.test_size


def test_ml_skoru_egitim_moduluyle_ayni(comparison):
    training = train_and_evaluate(LABELS_PATH, DOCUMENTS_DIR, n_estimators=40)
    assert comparison.ml_metrics == training.metrics
    assert comparison.ml_confusion_matrix == training.confusion_matrix


def test_rapor_ham_belge_metinleri_icermez(tmp_path, comparison):
    path = tmp_path / "reports" / "result.json"
    save_comparison_report(comparison, path)
    result = json.loads(path.read_text(encoding="utf-8"))
    assert result["test_size"] == comparison.test_size
    assert result["rule_label_mapping"] == {
        "ALLOW": "SAFE", "REVIEW": "SENSITIVE", "QUARANTINE": "SENSITIVE"
    }
    assert result["confusion_matrix_labels"] == ["SAFE", "SENSITIVE"]
    assert "test_filenames" not in result
    assert "test_documents" not in result
    assert "test_predictions" not in result
