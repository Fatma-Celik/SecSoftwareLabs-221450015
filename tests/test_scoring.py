"""Risk puanlama motorunun birim ve entegrasyon testleri."""

import pytest

from src.models import Document, Finding, ScanResult
from src.scoring import assess_document, calculate_risk


def finding(kind: str, count: int = 1) -> Finding:
    """Gercek kisisel veri icermeyen test bulgusu."""
    return Finding(
        rule_id="TEST",
        rule_name="Sentetik test kurali",
        finding_type=kind,
        finding_count=count,
        severity="LOW",
        reason="Sentetik test verisi",
    )


def test_bulgu_yoksa_low_allow():
    result = calculate_risk([])
    assert (result["risk_score"], result["risk_level"], result["decision"]) == (
        0, "LOW", "ALLOW"
    )


def test_tek_email_dusuk_risk():
    result = calculate_risk([finding("EMAIL")])
    assert result["risk_score"] == 10
    assert result["decision"] == "ALLOW"


def test_email_telefon_orta_risk_ve_bonus():
    result = calculate_risk([finding("EMAIL"), finding("PHONE")])
    assert result["risk_score"] == 40  # 10 + 15 + 15 bonus
    assert result["risk_level"] == "MEDIUM"
    assert result["decision"] == "REVIEW"
    assert "birden fazla veri turu: +15" in result["decision_reason"]


def test_kart_ve_gizlilik_yuksek_risk():
    result = calculate_risk([finding("CARD_LIKE"), finding("SECRET_KEYWORD")])
    assert result["risk_score"] == 70  # 35 + 20 + 15 bonus
    assert result["risk_level"] == "HIGH"
    assert result["decision"] == "QUARANTINE"


def test_tekrarlanan_bulgular_esik_ve_ust_sinir():
    assert calculate_risk([finding("EMAIL", 2)])["risk_score"] == 20
    assert calculate_risk([finding("EMAIL", 3)])["risk_score"] == 30
    assert calculate_risk([finding("CARD_LIKE", 20)])["risk_score"] == 100


def test_ayni_tur_bulgular_birlikte_sayilir():
    result = calculate_risk([finding("EMAIL", 1), finding("EMAIL", 2)])
    assert result["risk_score"] == 30
    assert "EMAIL: 3 bulgu" in result["decision_reason"]


def test_ayni_girdi_ayni_sonucu_verir():
    findings = [finding("PHONE", 2), finding("SECRET_KEYWORD", 1)]
    assert calculate_risk(findings) == calculate_risk(list(reversed(findings)))


@pytest.mark.parametrize("kind,count", [
    ("UNKNOWN", 1), ("EMAIL", 0), ("PHONE", -1), ("EMAIL", True),
])
def test_gecersiz_bulgu_kontrollu_hata_verir(kind, count):
    with pytest.raises(ValueError):
        calculate_risk([finding(kind, count)])


def test_gercek_dokuman_akisi_scanresult_uretir():
    text = "E-posta: demo@example.com; Telefon: 0532 123 45 67"
    document = Document(
        filename="sentetik_ornek.txt",
        file_type=".txt",
        text=text,
        size=len(text.encode("utf-8")),
    )
    result = assess_document(document)
    assert isinstance(result, ScanResult)
    assert result.filename == "sentetik_ornek.txt"
    assert {item.finding_type for item in result.findings} == {"EMAIL", "PHONE"}
    assert result.risk_score == 40
    assert result.risk_level == "MEDIUM"
    assert result.decision == "REVIEW"
    assert result.ml_prediction is None
    assert "demo@example.com" not in result.decision_reason
    assert "0532 123 45 67" not in result.decision_reason
