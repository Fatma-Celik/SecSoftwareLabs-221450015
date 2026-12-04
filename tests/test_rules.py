"""Hassas veri tespit motorunun birim testleri."""

from src.models import Document
from src.rules import (
    detect_emails,
    detect_phones,
    detect_card_like,
    passes_luhn,
    scan_document,
    detect_secret_keywords,
    mask_email,
    mask_card_number,
    mask_phone_number,
    mask_sensitive_text,
    analyze_card_candidates,
)


def test_email_kurali_iki_adresi_bulur_ve_ham_degeri_saklamaz():
    text = "Iletisim: test@example.com; destek@ornek.com"
    findings = detect_emails(text)

    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_id == "R001"
    assert finding.finding_type == "EMAIL"
    assert finding.finding_count == 2
    assert "test@example.com" not in finding.reason
    assert "destek@ornek.com" not in finding.reason


def test_email_icermeyen_metinde_bulgu_yoktur():
    assert detect_emails("Bu belgede e-posta adresi yok.") == []


def test_document_nesnesi_ile_tarama_calisir():
    text = "E-posta: kisi@example.com"
    document = Document(
        filename="ornek.txt",
        file_type=".txt",
        text=text,
        size=len(text.encode("utf-8")),
    )
    findings = scan_document(document)

    assert len(findings) == 1
    assert findings[0].finding_count == 1

def test_telefon_kurali_uc_farkli_bicimi_bulur():
    text = (
        "Cep: 0532 123 45 67; "
        "Ikinci hat: +90 (532) 123 45 68; "
        "Sabit: 0212 123 45 67"
    )
    findings = detect_phones(text)

    assert len(findings) == 1
    finding = findings[0]
    assert finding.rule_id == "R002"
    assert finding.finding_type == "PHONE"
    assert finding.finding_count == 3
    assert finding.severity == "MEDIUM"
    assert "0532 123 45 67" not in finding.reason
    assert "+90 (532) 123 45 68" not in finding.reason


def test_telefon_icermeyen_metinde_bulgu_yoktur():
    assert detect_phones(
        "Bu dosyada telefon numarasi bulunmuyor."
    ) == []


def test_telefon_kurali_uzun_sayi_icinden_numara_secmez():
    assert detect_phones("Siparis numarasi: 053212345678") == []
    assert detect_phones("Siparis numarasi: 1234567890123456") == []


def test_telefon_kurali_bosluk_olmadan_yazilan_numarayi_bulur():
    findings = detect_phones("Tel: 05321234567")

    assert len(findings) == 1
    assert findings[0].finding_count == 1


def test_dokumanda_email_ve_telefon_ayri_bulgu_olur():
    text = "E-posta: kisi@example.com; Telefon: +90 532 123 45 67"

    document = Document(
        filename="iletisim.txt",
        file_type=".txt",
        text=text,
        size=len(text.encode("utf-8")),
    )

    findings = scan_document(document)

    assert {finding.finding_type for finding in findings} == {
        "EMAIL", "PHONE"
    }
    assert all(finding.finding_count == 1 for finding in findings)


# Yalnizca test icin uretilmis sentetik sayidir.
SYNTHETIC_CARD_LIKE = "9999123400000000"


def test_luhn_dogrulama():
    assert passes_luhn(SYNTHETIC_CARD_LIKE)
    assert not passes_luhn("1234567890123456")
    assert not passes_luhn("0000000000000000")
    assert not passes_luhn("123456789012")


def test_kart_benzeri_sayiyi_bulur_ve_ham_degeri_dondurmez():
    result = detect_card_like(
        f"Sentetik numara: {SYNTHETIC_CARD_LIKE}"
    )

    assert len(result) == 1
    finding = result[0]

    assert finding.rule_id == "R003"
    assert finding.finding_type == "CARD_LIKE"
    assert finding.finding_count == 1
    assert finding.severity == "HIGH"
    assert SYNTHETIC_CARD_LIKE not in finding.reason


def test_kart_benzeri_sayinin_bosluklu_ve_tireli_bicimleri():
    number = SYNTHETIC_CARD_LIKE

    spaced = " ".join(
        number[i:i+4] for i in range(0, 16, 4)
    )
    dashed = "-".join(
        number[i:i+4] for i in range(0, 16, 4)
    )

    result = detect_card_like(
        f"Ilk: {spaced}; ikinci: {dashed}"
    )

    assert len(result) == 1
    assert result[0].finding_count == 2


def test_siparis_numarasi_icin_yanlis_pozitif_azalir():
    import re

    text = "Siparis numarasi: 1234567890123456"

    # Ilkel kural yanlis pozitif olusturur.
    assert len(re.findall(
        r"(?<![0-9])[0-9]{16}(?![0-9])", text
    )) == 1

    # Iyilestirilmis kural bunu eler.
    assert detect_card_like(text) == []


def test_uzun_numaranin_alt_parcasi_eslesmez():
    assert detect_card_like(
        "Ornek: 99991234000000001234"
    ) == []

    assert detect_card_like(
        "Ornek: 9999 1234 0000 0000 0000"
    ) == []


def test_dokumanda_email_telefon_ve_kart_ayri_bulunur():
    text = (
        "E-posta: kisi@example.com; "
        "Telefon: 0532 123 45 67; "
        f"Sentetik numara: {SYNTHETIC_CARD_LIKE}"
    )

    document = Document(
        filename="uc_bulgu.txt",
        file_type=".txt",
        text=text,
        size=len(text.encode("utf-8")),
    )

    findings = scan_document(document)

    assert {f.finding_type for f in findings} == {
        "EMAIL", "PHONE", "CARD_LIKE"
    }

    assert all(f.finding_count == 1 for f in findings)
def test_gizlilik_kelimeleri_buyuk_kucuk_harf_farketmez():
    text = "SECRET confidential Internal"

    findings = detect_secret_keywords(text)

    assert len(findings) == 1
    assert findings[0].rule_id == "R004"
    assert findings[0].finding_type == "SECRET_KEYWORD"
    assert findings[0].finding_count == 3
    assert findings[0].severity == "MEDIUM"


def test_kelime_icindeki_ifadeler_yanlis_eslesmez():
    text = "secretary confidentially internalization"

    assert detect_secret_keywords(text) == []


def test_gizlilik_kelimesi_olmayan_belge():
    text = "Bu belge normal bir bilgilendirme metnidir."

    assert detect_secret_keywords(text) == []


def test_dort_kural_ayni_dokumanda_calisir():
    text = (
        "E-posta: test@example.com\n"
        "Telefon: 0532 123 45 67\n"
        "Sentetik kart benzeri sayi: 9999123400000000\n"
        "Belge: CONFIDENTIAL"
    )

    document = Document(
        filename="ornek.txt",
        file_type=".txt",
        text=text,
        size=len(text.encode("utf-8")),
    )

    findings = scan_document(document)

    assert {f.finding_type for f in findings} == {
        "EMAIL",
        "PHONE",
        "CARD_LIKE",
        "SECRET_KEYWORD",
    }

    assert all(f.finding_count == 1 for f in findings)

def test_email_maskeleme():
    assert mask_email("ali@example.com") == "a***@example.com"
    assert mask_email("bozuk") == "***"


def test_kart_numarasi_maskeleme():
    result = mask_card_number("9999 1234 0000 0000")

    assert result == "**** **** **** 0000"
    assert mask_card_number("123") == "****"


def test_telefon_numarasi_maskeleme():
    result = mask_phone_number("0532 123 45 67")

    assert result == "*** *** 4567"


def test_hassas_verilerin_metinde_maskelenmesi():
    text = (
        "E-posta: ali@example.com "
        "Telefon: 0532 123 45 67 "
        "Kart: 9999123400000000"
    )

    result = mask_sensitive_text(text)

    assert "ali@example.com" not in result
    assert "0532 123 45 67" not in result
    assert "9999123400000000" not in result

    assert "a***@example.com" in result
    assert "*** *** 4567" in result
    assert "**** **** **** 0000" in result


def test_siparis_numarasinda_luhn_once_sonra_farki():
    result = analyze_card_candidates(
        "Siparis no: 1234567890123456"
    )

    assert result == {
        "candidate_count": 1,
        "accepted_count": 0,
        "rejected_count": 1,
    }

    assert detect_card_like(
        "Siparis no: 1234567890123456"
    ) == []


def test_iyilestirme_kart_benzeri_sentetik_ornegi_korur():
    text = f"Sentetik kart adayi: {SYNTHETIC_CARD_LIKE}"

    assert analyze_card_candidates(text) == {
        "candidate_count": 1,
        "accepted_count": 1,
        "rejected_count": 0,
    }

    assert detect_card_like(text)[0].finding_count == 1


def test_birden_cok_aday_icin_oncesi_sonrasi_sayilari():
    text = (
        f"Siparis: 1234567890123456; "
        f"Sentetik: {SYNTHETIC_CARD_LIKE}"
    )

    assert analyze_card_candidates(text) == {
        "candidate_count": 2,
        "accepted_count": 1,
        "rejected_count": 1,
    }

    assert detect_card_like(text)[0].finding_count == 1


def test_luhn_gecmeyen_aday_bulgu_degil_ama_maskelenir():
    text = "Siparis: 1234567890123456"

    assert detect_card_like(text) == []

    masked = mask_sensitive_text(text)

    assert "1234567890123456" not in masked
    assert "**** **** **** 3456" in masked


