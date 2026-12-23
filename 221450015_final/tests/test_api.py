import pytest
from fastapi.testclient import TestClient

from src import api, quarantine, security

client = TestClient(api.app)

HASSAS_METIN = (
    "GİZLİ rapor. İletişim: ali@ornek.com, 0532 123 45 67. "
    "Kart: 4111 1111 1111 1111. CONFIDENTIAL"
)


@pytest.fixture(autouse=True)
def ortam(tmp_path, monkeypatch):
    """Her test için geçici klasörler ve boş bir tarama geçmişi hazırlar."""
    belgeler = tmp_path / "documents"
    belgeler.mkdir()
    monkeypatch.setattr(security, "BASE_DIR", belgeler.resolve())
    monkeypatch.setattr(quarantine, "QUARANTINE_DIR", tmp_path / "quarantine")
    monkeypatch.delenv("N8N_WEBHOOK_URL", raising=False)
    api.SCAN_RESULTS.clear()
    return belgeler


def test_normal_dosya_taranir(ortam):
    (ortam / "not.txt").write_text("Toplantıda proje planı görüşüldü.", encoding="utf-8")
    cevap = client.post("/api/scan", json={"filename": "not.txt"})
    assert cevap.status_code == 200
    assert cevap.json()["decision"] == "ALLOW"


def test_path_traversal_403():
    cevap = client.post("/api/scan", json={"filename": "../../requirements.txt"})
    assert cevap.status_code == 403


def test_olmayan_dosya_404():
    cevap = client.post("/api/scan", json={"filename": "yok.txt"})
    assert cevap.status_code == 404


def test_bozuk_json_422(ortam):
    (ortam / "bozuk.json").write_text("{bu json degil", encoding="utf-8")
    cevap = client.post("/api/scan", json={"filename": "bozuk.json"})
    assert cevap.status_code == 422


def test_riskli_tarama_incidents_ve_stats_te_gorunur(ortam):
    (ortam / "riskli.txt").write_text(HASSAS_METIN, encoding="utf-8")
    client.post("/api/scan", json={"filename": "riskli.txt"})

    olaylar = client.get("/api/incidents").json()
    assert [o["filename"] for o in olaylar] == ["riskli.txt"]

    istatistik = client.get("/api/stats").json()
    assert istatistik["total_scans"] == 1

def test_yuklenen_dosya_taranir():
    dosya = {"dosya": ("not.txt", "Toplantı notları".encode("utf-8"), "text/plain")}
    cevap = client.post("/api/upload", files=dosya)
    assert cevap.status_code == 200
    assert cevap.json()["filename"] == "yuklenen_not.txt"


def test_izinsiz_uzanti_yuklenemez():
    dosya = {"dosya": ("zararli.exe", b"x", "application/octet-stream")}
    cevap = client.post("/api/upload", files=dosya)
    assert cevap.status_code == 415


def test_dosya_listesi_sadece_izinli_turleri_gosterir(ortam):
    (ortam / "a.txt").write_text("x")
    (ortam / "b.exe").write_text("x")
    assert client.get("/api/documents").json() == ["a.txt"]

def test_tarama_sonucu_dosya_adiyla_alinir(ortam):
    (ortam / "riskli.txt").write_text(HASSAS_METIN, encoding="utf-8")
    client.post("/api/scan", json={"filename": "riskli.txt"})
    cevap = client.get("/api/results/riskli.txt")
    assert cevap.status_code == 200
    assert len(cevap.json()["findings"]) > 0


def test_taranmamis_dosyanin_sonucu_404():
    assert client.get("/api/results/yok.txt").status_code == 404

def test_buyuk_dosya_yuklenemez():
    from src import security
    dosya = {"dosya": ("buyuk.txt", b"a" * (security.MAX_FILE_SIZE + 1), "text/plain")}
    cevap = client.post("/api/upload", files=dosya)
    assert cevap.status_code == 413