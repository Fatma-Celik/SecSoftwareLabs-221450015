"""DLP analizörünün REST API'si."""

from collections import Counter
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import RedirectResponse
from pydantic import BaseModel

from src import security
from src.models import ScanResult
from src.parser import ParseError
from src.pipeline import scan_file
from src.security import (
    ALLOWED_EXTENSIONS,
    FileTooLargeError,
    SecurityError,
    UnsupportedFileTypeError,
    save_upload,
)

app = FastAPI(title="DLP Doküman Risk Analizörü")

SCAN_RESULTS: list[ScanResult] = []


class ScanRequest(BaseModel):
    """Tarama isteği: taranacak dosyanın data/documents içindeki adı."""

    filename: str


def guvenlik_hatasi(hata: SecurityError) -> HTTPException:
    """Güvenlik hatasını türüne uygun HTTP koduna çevirir."""
    if isinstance(hata, UnsupportedFileTypeError):
        return HTTPException(status_code=415, detail=str(hata))
    if isinstance(hata, FileTooLargeError):
        return HTTPException(status_code=413, detail=str(hata))
    return HTTPException(status_code=403, detail=str(hata))


@app.get("/", include_in_schema=False)
def ana_sayfa():
    """Ana adrese gelenleri API test sayfasına yönlendirir."""
    return RedirectResponse(url="/docs")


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
        raise guvenlik_hatasi(hata)
    except FileNotFoundError as hata:
        raise HTTPException(status_code=404, detail=str(hata))
    except ParseError as hata:
        raise HTTPException(status_code=422, detail=str(hata))

    SCAN_RESULTS.append(sonuc)
    return asdict(sonuc)


@app.post("/api/upload")
def upload(dosya: UploadFile):
    """Yüklenen dosyayı kaydeder ve hemen tarar."""
    icerik = dosya.file.read(security.MAX_FILE_SIZE + 1)
    try:
        yeni_ad = save_upload(dosya.filename or "", icerik)
    except SecurityError as hata:
        raise guvenlik_hatasi(hata)
    return scan(ScanRequest(filename=yeni_ad))


@app.get("/api/documents")
def documents():
    """Tarama klasöründeki dosyaların adlarını listeler."""
    return sorted(
        p.name
        for p in security.BASE_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in ALLOWED_EXTENSIONS
    )


@app.get("/api/results/{filename}")
def result(filename: str):
    """Bu oturumda taranmış bir dosyanın son tarama sonucunu döndürür."""
    for sonuc in reversed(SCAN_RESULTS):
        if sonuc.filename == filename:
            return asdict(sonuc)
    raise HTTPException(status_code=404, detail="Bu dosya için tarama sonucu bulunamadı")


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