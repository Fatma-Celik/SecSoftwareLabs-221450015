"""Hassas veri tespit motorunun birim testleri."""

from src.models import Document
from src.rules import detect_emails, scan_document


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