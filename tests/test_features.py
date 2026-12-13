"""Is Paketi 10: sayisal ozellik cikarimi testleri."""

from pathlib import Path

import pandas as pd
import pytest

from src.features import FEATURE_NAMES, build_feature_matrix, extract_features
from src.models import Document
from src.parser import parse_directory, parse_file
from src.rules import scan_document


def document(text: str, file_type: str = "txt", size: int | None = None) -> Document:
    return Document(
        filename=f"sentetik.{file_type.lstrip('.')}",
        file_type=file_type,
        text=text,
        size=len(text.encode("utf-8")) if size is None else size,
    )


def test_ozellik_anahtarlari_sabit_sirada():
    features = extract_features(document("Normal bir belge."))
    assert tuple(features) == FEATURE_NAMES
    assert len(FEATURE_NAMES) == 16
    assert all(isinstance(value, (int, float)) for value in features.values())


def test_bos_belge_sifir_degerleri():
    features = extract_features(document(""))
    assert features["email_count"] == 0
    assert features["finding_type_count"] == 0
    assert features["char_count"] == 0
    assert features["line_count"] == 0
    assert features["digit_ratio"] == 0.0
    assert features["file_type_txt"] == 1


def test_dort_bulgu_turunu_ayri_sayar():
    text = (
        "Eposta: test@example.com\n"
        "Telefon: 0532 123 45 67\n"
        "Kart: 9999123400000000\n"
        "Belge: CONFIDENTIAL"
    )
    features = extract_features(document(text))
    assert (features["email_count"], features["phone_count"],
            features["card_count"], features["keyword_count"]) == (1, 1, 1, 1)
    assert features["finding_type_count"] == 4
    assert features["card_candidate_count"] == 1
    assert features["card_rejected_count"] == 0


def test_tekrarlanan_bulgularin_sayisi_korunur():
    features = extract_features(document("a@example.com b@example.com SECRET SECRET"))
    assert features["email_count"] == 2
    assert features["keyword_count"] == 2
    assert features["finding_type_count"] == 2


def test_luhn_gecmeyen_siparis_numarasi_ayri_ozellik():
    features = extract_features(document("Siparis numarasi: 1234567890123456"))
    assert features["card_candidate_count"] == 1
    assert features["card_rejected_count"] == 1
    assert features["card_count"] == 0


def test_gercek_kart_olmayan_sentetik_luhn_adayi_sayilir():
    features = extract_features(document("Sentetik ornek: 9999123400000000"))
    assert features["card_candidate_count"] == 1
    assert features["card_rejected_count"] == 0
    assert features["card_count"] == 1


@pytest.mark.parametrize("file_type,expected_column", [
    (".TXT", "file_type_txt"),
    ("csv", "file_type_csv"),
    (".json", "file_type_json"),
])
def test_uzanti_ozellikleri(file_type, expected_column):
    features = extract_features(document("icerik", file_type))
    assert features[expected_column] == 1
    assert sum(features[f"file_type_{kind}"] for kind in ("txt", "csv", "json")) == 1


def test_dosya_adi_ve_etiket_ozelliklere_sizmaz():
    first = document("SECRET")
    second = Document(filename="SENSITIVE_T99_999.txt", file_type="txt",
                      text=first.text, size=first.size)
    assert extract_features(first) == extract_features(second)
    assert not any("label" in name or "template" in name or "filename" in name
                   for name in FEATURE_NAMES)


def test_belgenin_uzunluk_sayi_orani_boyutu():
    features = extract_features(document("A1\nB2", size=77))
    assert features["char_count"] == 5
    assert features["word_count"] == 2
    assert features["line_count"] == 2
    assert features["digit_count"] == 2
    assert features["digit_ratio"] == pytest.approx(2 / 5)
    assert features["file_size_bytes"] == 77


def test_matris_kolonlari_ve_satir_sirasi():
    docs = [document("test@example.com"), document("Sadece normal yazi.")]
    frame = build_feature_matrix(docs)
    assert isinstance(frame, pd.DataFrame)
    assert list(frame.columns) == list(FEATURE_NAMES)
    assert frame.shape == (2, 16)
    assert frame.iloc[0]["email_count"] == 1
    assert frame.iloc[1]["email_count"] == 0
    assert frame.isna().sum().sum() == 0


def test_bos_matriste_de_kolonlar_kalir():
    frame = build_feature_matrix([])
    assert frame.empty
    assert list(frame.columns) == list(FEATURE_NAMES)


@pytest.mark.parametrize("invalid_size", [-1, 2.5, True])
def test_gecersiz_dosya_boyutu_hatasi(invalid_size):
    with pytest.raises(ValueError, match="size"):
        extract_features(document("metin", size=invalid_size))


def test_desteklenmeyen_dosya_turu_hatasi():
    with pytest.raises(ValueError, match="Desteklenmeyen"):
        extract_features(document("metin", "pdf"))


def test_document_olmayan_girdi_hatasi():
    with pytest.raises(TypeError, match="Document"):
        extract_features("belge degil")


def test_tum_veri_seti_parser_ile_ozellige_donusur():
    root = Path(__file__).resolve().parents[1] / "data" / "documents"
    if not root.is_dir():
        pytest.skip("Paylasilan sentetik veri dosyalari henüz eklenmemis")
    docs, errors = parse_directory(root)
    assert not errors
    assert len(docs) >= 600
    frame = build_feature_matrix(docs)
    assert frame.shape == (len(docs), 16)
    assert frame.isna().sum().sum() == 0
    assert (frame["finding_type_count"] <= 4).all()
    assert (frame["card_rejected_count"] <= frame["card_candidate_count"]).all()
    # Kural bulgularindan hesaplandigini, etiket tablosundan alinmadigini dogrula.
    assert (frame["card_count"] == [next(
        (f.finding_count for f in scan_document(doc) if f.finding_type == "CARD_LIKE"), 0
    ) for doc in docs]).all()
