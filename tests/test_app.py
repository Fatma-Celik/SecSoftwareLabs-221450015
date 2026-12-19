import pytest
import requests

from src import app as ui


class FakeResponse:
    def __init__(self, status, body):
        self.status_code = status
        self.ok = status < 400
        self._body = body

    def json(self):
        return self._body


@pytest.fixture
def fake_api(monkeypatch):
    calls = []
    routes = {}

    def fake_request(method, url, **kwargs):
        path = url.replace(ui.API_URL, "")
        calls.append((method, path, kwargs))
        handler = routes[(method, path)]
        return handler(kwargs) if callable(handler) else handler

    monkeypatch.setattr(ui.requests, "request", fake_request)
    return routes, calls


def test_tarama_dosya_adini_govdede_gonderir(fake_api):
    routes, calls = fake_api
    routes[("POST", "/api/scan")] = FakeResponse(200, {"filename": "a.txt", "decision": "ALLOW"})
    assert ui.scan_file("a.txt")["decision"] == "ALLOW"
    assert calls[0][2]["json"] == {"filename": "a.txt"}


def test_yukleme_dosya_alanini_kullanir(fake_api):
    routes, calls = fake_api
    routes[("POST", "/api/upload")] = FakeResponse(200, {"filename": "yuklenen_a.txt"})
    ui.upload_file("a.txt", b"merhaba")
    assert calls[0][2]["files"] == {"dosya": ("a.txt", b"merhaba")}


@pytest.mark.parametrize("status, text", [
    (403, "Erişim reddedildi"),
    (404, "Dosya bulunamadı"),
    (422, "Dosya okunamadı"),
])
def test_hata_kodlari_anlasilir_mesaja_donusur(fake_api, status, text):
    routes, _ = fake_api
    routes[("POST", "/api/scan")] = FakeResponse(status, {"detail": "ayrıntı"})
    with pytest.raises(ui.ApiError) as info:
        ui.scan_file("x.txt")
    assert info.value.status == status
    assert text in str(info.value)
    assert "ayrıntı" in str(info.value)


def test_karantinadaki_dosya_olaylardan_bulunur(fake_api):
    routes, _ = fake_api
    routes[("POST", "/api/scan")] = FakeResponse(404, {"detail": "Dosya bulunamadı"})
    routes[("GET", "/api/incidents")] = FakeResponse(200, [
        {"filename": "b.txt", "risk_score": 50, "decision": "REVIEW", "finding_types": ["EMAIL"],
         "scanned_at": "2026-12-18T10:00:00"},
        {"filename": "a.txt", "risk_score": 95, "decision": "QUARANTINE",
         "finding_types": ["EMAIL", "CARD_LIKE"], "scanned_at": "2026-12-18T11:00:00"},
    ])
    result = ui.lookup_file("a.txt")
    assert result["from_incidents"] is True
    assert result["risk_score"] == 95
    assert result["decision"] == "QUARANTINE"
    assert [f["finding_type"] for f in result["findings"]] == ["EMAIL", "CARD_LIKE"]


def test_olaylarda_da_yoksa_404_hatasi_kalir(fake_api):
    routes, _ = fake_api
    routes[("POST", "/api/scan")] = FakeResponse(404, {"detail": "Dosya bulunamadı"})
    routes[("GET", "/api/incidents")] = FakeResponse(200, [])
    with pytest.raises(ui.ApiError) as info:
        ui.lookup_file("yok.txt")
    assert info.value.status == 404


def test_api_kapaliysa_anlasilir_mesaj(monkeypatch):
    def down(*args, **kwargs):
        raise requests.ConnectionError()

    monkeypatch.setattr(ui.requests, "request", down)
    with pytest.raises(ui.ApiError) as info:
        ui.get_stats()
    assert "API'ye ulaşılamıyor" in str(info.value)
    assert ui.get_health() is False


def test_dagilim_sabit_sirada_ve_eksikler_sifir():
    rows = ui.distribution({"QUARANTINE": 2, "ALLOW": 1}, ui.DECISIONS)
    assert rows == [
        {"kategori": "ALLOW", "sayı": 1},
        {"kategori": "REVIEW", "sayı": 0},
        {"kategori": "QUARANTINE", "sayı": 2},
    ]


def test_kural_karari_ml_etiketine_cevrilir():
    assert ui.rule_label("ALLOW") == "SAFE"
    assert ui.rule_label("REVIEW") == "SENSITIVE"
    assert ui.rule_label("QUARANTINE") == "SENSITIVE"


def test_grafik_satirlari_yuzde_etiket_ve_renk_icerir():
    rows = ui.chart_rows(ui.distribution({"ALLOW": 1, "QUARANTINE": 3}, ui.DECISIONS), ui.STATUS_COLORS)
    assert [r["oran"] for r in rows] == [25, 0, 75]
    assert rows[0]["etiket"] == "1  (%25)"
    assert rows[0]["renk"] == ui.STATUS_COLORS["ALLOW"]
    assert rows[2]["renk"] == ui.STATUS_COLORS["QUARANTINE"]


def test_grafik_satirlari_bos_veride_cokmez():
    rows = ui.chart_rows(ui.distribution({}, ui.FILE_TYPES))
    assert all(r["sayı"] == 0 and r["oran"] == 0 for r in rows)
    assert all(r["renk"] == ui.NEUTRAL_COLOR for r in rows)