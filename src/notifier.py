"""Riskli tarama sonuçlarını n8n webhook'u üzerinden bildirir."""

import json
import logging
import os
import urllib.request

from dotenv import load_dotenv

from src.models import ScanResult

load_dotenv()
logger = logging.getLogger("notifier")

BILDIRIM_KARARLARI = {"REVIEW", "QUARANTINE"}


def notify(sonuc: ScanResult) -> bool:
    """Karar REVIEW veya QUARANTINE ise n8n'e bildirim gönderir. Gönderildiyse True döndürür."""
    url = os.getenv("N8N_WEBHOOK_URL")
    if not url or sonuc.decision not in BILDIRIM_KARARLARI:
        return False

    veri = {
        "filename": sonuc.filename,
        "risk_score": sonuc.risk_score,
        "decision": sonuc.decision,
        "scanned_at": sonuc.scanned_at,
    }
    istek = urllib.request.Request(
        url,
        data=json.dumps(veri).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(istek, timeout=3):
            pass
    except OSError as hata:
        logger.warning("n8n bildirimi gönderilemedi: %s", type(hata).__name__)
        return False

    return True