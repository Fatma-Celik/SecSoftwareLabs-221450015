import pytest

from src import quarantine
from src.quarantine import quarantine_file


@pytest.fixture
def klasorler(tmp_path, monkeypatch):
    """Geçici bir tarama klasörü ve karantina klasörü hazırlar."""
    tarama = tmp_path / "documents"
    karantina = tmp_path / "quarantine"
    tarama.mkdir()
    monkeypatch.setattr(quarantine, "QUARANTINE_DIR", karantina)
    return tarama, karantina


def test_dosya_karantinaya_tasinir(klasorler):
    tarama, karantina = klasorler
    kaynak = tarama / "riskli.txt"
    kaynak.write_text("gizli içerik")

    hedef = quarantine_file(kaynak, 85, "Test")

    assert hedef == karantina / "riskli.txt"
    assert hedef.read_text() == "gizli içerik"
    assert not kaynak.exists()


def test_ayni_adli_dosyanin_uzerine_yazilmaz(klasorler):
    tarama, karantina = klasorler

    ilk = tarama / "rapor.txt"
    ilk.write_text("birinci")
    quarantine_file(ilk, 80, "Test")

    ikinci = tarama / "rapor.txt"
    ikinci.write_text("ikinci")
    hedef = quarantine_file(ikinci, 90, "Test")

    assert hedef.name == "rapor_1.txt"
    assert (karantina / "rapor.txt").read_text() == "birinci"
    assert (karantina / "rapor_1.txt").read_text() == "ikinci"


def test_tasima_hatasi_programi_cokertmez(klasorler):
    tarama, _ = klasorler
    olmayan = tarama / "yok.txt"

    sonuc = quarantine_file(olmayan, 85, "Test")

    assert sonuc is None