import pytest

from src import security
from src.security import SecurityError, save_upload, validate_path

@pytest.fixture
def test_klasoru(tmp_path, monkeypatch):
    """Her test için geçici, boş bir tarama klasörü hazırlar."""
    klasor = tmp_path.resolve()
    monkeypatch.setattr(security, "BASE_DIR", klasor)
    return klasor


def test_gecerli_dosya_kabul_edilir(test_klasoru):
    (test_klasoru / "ornek.txt").write_text("merhaba")
    yol = validate_path("ornek.txt")
    assert yol.name == "ornek.txt"


def test_path_traversal_engellenir(test_klasoru):
    with pytest.raises(SecurityError):
        validate_path("../../requirements.txt")


def test_mutlak_yol_engellenir(test_klasoru):
    disaridaki = test_klasoru.parent / "klasor_disi.txt"
    disaridaki.write_text("x")
    with pytest.raises(SecurityError):
        validate_path(str(disaridaki))


def test_olmayan_dosya(test_klasoru):
    with pytest.raises(FileNotFoundError):
        validate_path("olmayan.txt")


def test_izinsiz_uzanti_reddedilir(test_klasoru):
    (test_klasoru / "zararli.exe").write_text("x")
    with pytest.raises(SecurityError):
        validate_path("zararli.exe")


def test_buyuk_dosya_reddedilir(test_klasoru):
    (test_klasoru / "buyuk.txt").write_bytes(b"a" * (security.MAX_FILE_SIZE + 1))
    with pytest.raises(SecurityError):
        validate_path("buyuk.txt")

def test_yuklenen_dosya_adindaki_klasor_atilir(test_klasoru):
    ad = save_upload("../../hack.txt", b"merhaba")
    assert ad == "yuklenen_hack.txt"
    assert (test_klasoru / "yuklenen_hack.txt").exists()


def test_ayni_adla_yukleme_uzerine_yazmaz(test_klasoru):
    save_upload("rapor.txt", b"birinci")
    ikinci = save_upload("rapor.txt", b"ikinci")
    assert ikinci == "yuklenen_rapor_1.txt"
    assert (test_klasoru / "yuklenen_rapor.txt").read_bytes() == b"birinci"