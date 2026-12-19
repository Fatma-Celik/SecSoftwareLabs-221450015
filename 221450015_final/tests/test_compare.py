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
    assert 0 < comparison.test_size < 650
    assert set(comparison.class_counts) == {"SAFE", "SENSITIVE"}
    assert all(count > 0 for count in comparison.class_counts.values())
    assert sum(comparison.class_counts.values()) == comparison.test_size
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


# Fatma'nin istedigi test kumesi disi farkli karar ornegi.
def test_ek_ornekte_kural_10_low_allow_verir(comparison):
    example = comparison.supplemental_example
    assert example["rule_score"] == 10
    assert example["rule_risk_level"] == "LOW"
    assert example["rule_decision"] == "ALLOW"
    assert example["rule_label"] == "SAFE"
    assert example["observed_features"] == {
        "email_count": 1,
        "finding_type_count": 1,
    }


def test_ek_ornekte_ml_farkli_sensitive_tahmin_eder(comparison):
    example = comparison.supplemental_example
    assert example["ml_prediction"] == "SENSITIVE"
    assert example["disagreement"] is True
    assert example["no_email_version_ml_prediction"] == "SAFE"
    # Ek ornek standart test kumesinin disindadir. Test kumesindeki
    # farkli tahmin sayisi veri guncellemeleriyle degisebilir.
    assert 0 <= comparison.disagreement_count <= comparison.test_size


def test_ek_ornekte_global_ozellik_onemleri_kayitli(comparison):
    example = comparison.supplemental_example
    scores = example["global_feature_importance"]
    assert 0.0 < scores["finding_type_count"] <= 1.0
    assert 0.0 < scores["email_count"] <= 1.0
    top = example["top_global_features"]
    assert len(top) == 5
    assert top[0]["feature"] == "finding_type_count"
    assert [x["importance"] for x in top] == sorted(
        (x["importance"] for x in top), reverse=True
    )


def test_ek_ornek_raporu_ham_email_saklamaz(tmp_path, comparison):
    path = tmp_path / "disagreement.json"
    save_comparison_report(comparison, path)
    raw = path.read_text(encoding="utf-8")
    data = json.loads(raw)
    assert "ali@ornek.com" not in raw
    assert "Toplantı notları" not in raw
    assert data["supplemental_example"]["disagreement"] is True
    assert data["disagreement_count"] == comparison.disagreement_count
    assert data["supplemental_example"]["evaluation_scope"].startswith("held_out")


def test_markdown_linkinde_email_iki_kez_bulunur():
    from src.models import Document
    from src.scoring import assess_document

    text = "Toplantı notları. İletişim: [ali@ornek.com](mailto:ali@ornek.com)"
    document = Document("ornek.txt", "txt", text, len(text.encode("utf-8")))
    result = assess_document(document)
    assert result.risk_score == 20
    assert result.risk_level == "LOW"
    assert result.decision == "ALLOW"
