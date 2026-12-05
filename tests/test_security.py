import pytest

from src import security
from src.security import SecurityError, validate_path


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
    with pytest.raises(SecurityError):
        validate_path("C:/Windows/win.ini")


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