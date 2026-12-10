"""DLP analizörünün REST API'si."""
from collections import Counter
from pathlib import Path
from dataclasses import asdict
from src.parser import ParseError
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from src.models import ScanResult
from src.pipeline import scan_file
from src.security import SecurityError

app = FastAPI(title="DLP Doküman Risk Analizörü")

SCAN_RESULTS: list[ScanResult] = []


class ScanRequest(BaseModel):
    """Tarama isteği: taranacak dosyanın data/documents içindeki adı."""

    filename: str


@app.get("/api/health")
def health():
    """API'nin çalıştığını kontrol etmek için."""
    return {"status": "ok"}


@app.post("/api/scan")
def scan(istek: ScanRequest):
    """Dosyayı tarar; risk puanını, kararı ve bulguları döndürür."""
    try:
        sonuc = scan_file(istek.filename)
    except SecurityError as hata:
        raise HTTPException(status_code=403, detail=str(hata))
    except FileNotFoundError as hata:
        raise HTTPException(status_code=404, detail=str(hata))
    except ParseError as hata:
        raise HTTPException(status_code=422, detail=str(hata))

    SCAN_RESULTS.append(sonuc)
    return asdict(sonuc)

@app.get("/api/incidents")
def incidents():
    """REVIEW ve QUARANTINE kararı alan taramaları listeler."""
    return [
        {
            "filename": s.filename,
            "risk_score": s.risk_score,
            "decision": s.decision,
            "finding_types": [f.finding_type for f in s.findings],
            "scanned_at": s.scanned_at,
        }
        for s in SCAN_RESULTS
        if s.decision in ("REVIEW", "QUARANTINE")
    ]


@app.get("/api/stats")
def stats():
    """Tüm taramaların özet istatistiklerini döndürür."""
    return {
        "total_scans": len(SCAN_RESULTS),
        "risk_levels": dict(Counter(s.risk_level for s in SCAN_RESULTS)),
        "decisions": dict(Counter(s.decision for s in SCAN_RESULTS)),
        "finding_types": dict(Counter(f.finding_type for s in SCAN_RESULTS for f in s.findings)),
        "file_types": dict(Counter(Path(s.filename).suffix.lstrip(".") for s in SCAN_RESULTS)),
    }