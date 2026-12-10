"""Riskli dosyaları karantina klasörüne taşır ve işlemi loglar."""

import logging
import shutil
from pathlib import Path

QUARANTINE_DIR = Path("data/quarantine").resolve()
LOG_FILE = Path("output/quarantine.log")

logger = logging.getLogger("quarantine")
if not logger.handlers:
    LOG_FILE.parent.mkdir(exist_ok=True)
    handler = logging.FileHandler(LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def benzersiz_hedef(dosya_adi: str) -> Path:
    """Karantinada aynı adlı dosya varsa sonuna sayı ekleyerek yeni bir ad bulur."""
    hedef = QUARANTINE_DIR / dosya_adi
    sayac = 1
    while hedef.exists():
        hedef = QUARANTINE_DIR / f"{Path(dosya_adi).stem}_{sayac}{Path(dosya_adi).suffix}"
        sayac += 1
    return hedef


def quarantine_file(kaynak: Path, risk_score: int, reason: str) -> Path | None:
    """Dosyayı karantinaya taşır. Başarılıysa yeni yolu, başarısızsa None döndürür."""
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    hedef = benzersiz_hedef(kaynak.name)

    try:
        shutil.move(kaynak, hedef)
    except OSError as hata:
        logger.error("Karantina başarısız | dosya=%s | hata=%s", kaynak.name, type(hata).__name__)
        return None

    logger.info("Karantinaya alındı | dosya=%s | hedef=%s | skor=%d | neden=%s",
                kaynak.name, hedef.name, risk_score, reason)
    return hedef