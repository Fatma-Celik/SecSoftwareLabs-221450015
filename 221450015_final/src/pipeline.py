"""Bir dosyanın uçtan uca taranması: güvenlik, okuma, kurallar, ML ve karantina."""

import logging

from src.ml_model import load_model, predict_document
from src.models import ScanResult
from src.parser import parse_file
from src.quarantine import quarantine_file
from src.scoring import assess_document
from src.security import validate_path
from src.notifier import notify

logger = logging.getLogger("pipeline")
_model = None


def get_model():
    """ML modelini ilk ihtiyaçta bir kez yükler; bulunamazsa None döndürür."""
    global _model
    if _model is None:
        try:
            _model = load_model()
        except FileNotFoundError:
            logger.warning("ML modeli bulunamadı, tahmin yapılmadan devam ediliyor")
    return _model


def scan_file(filename: str) -> ScanResult:
    """Dosyayı tarar, ML tahminini ekler ve gerekirse karantinaya alır."""
    yol = validate_path(filename)
    belge = parse_file(yol)
    sonuc = assess_document(belge)

    model = get_model()
    if model is not None:
        sonuc.ml_prediction = predict_document(model, belge)

    if sonuc.decision == "QUARANTINE":
        kurallar = ", ".join(f.rule_id for f in sonuc.findings)
        gerekce = f"Kurallar: {kurallar} | {sonuc.decision_reason}"
        hedef = quarantine_file(yol, sonuc.risk_score, gerekce)
        if hedef is None:
            sonuc.decision_reason += " Dosya karantinaya taşınamadı."
    
    notify(sonuc)
    return sonuc