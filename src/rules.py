"""Dokumanlardaki hassas veri kaliplarini tespit eden kurallar."""

import re

from src.models import Document, Finding


EMAIL_PATTERN = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@(?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,}(?![A-Za-z0-9.-])"
)


def detect_emails(text: str) -> list[Finding]:
    """Metindeki e-posta benzeri ifadeleri sayar; ham degerleri dondurmez."""
    matches = EMAIL_PATTERN.findall(text)

    if not matches:
        return []

    return [
        Finding(
            rule_id="R001",
            rule_name="E-posta adresi tespiti",
            finding_type="EMAIL",
            finding_count=len(matches),
            severity="LOW",
            reason=f"Belgede {len(matches)} e-posta adresi benzeri ifade bulundu.",
        )
    ]

PHONE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])"
    r"(?:(?:\+90|0090)[\s.-]?|0[\s.-]?)"
    r"(?:\([2-5]\d{2}\)|[2-5]\d{2})"
    r"[\s.-]?\d{3}[\s.-]?\d{2}[\s.-]?\d{2}"
    r"(?![A-Za-z0-9])"
)


def detect_phones(text: str) -> list[Finding]:
    """Turkiye telefon numarasina benzeyen ifadeleri sayar; degerleri saklamaz."""
    matches = PHONE_PATTERN.findall(text)

    if not matches:
        return []

    return [
        Finding(
            rule_id="R002",
            rule_name="Telefon numarasi tespiti",
            finding_type="PHONE",
            finding_count=len(matches),
            severity="MEDIUM",
            reason=f"Belgede {len(matches)} telefon numarasi benzeri ifade bulundu.",
        )
    ]

def scan_document(document: Document) -> list[Finding]:
    """Bir dokumani tarar ve tespit edilen bulgulari listeler."""
    findings: list[Finding] = []

    findings.extend(detect_emails(document.text))
    findings.extend(detect_phones(document.text))

    return findings