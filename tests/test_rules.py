"""Hassas veri tespit motorunun birim testleri."""

from src.models import Document
from src.rules import detect_emails, detect_phones, scan_document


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