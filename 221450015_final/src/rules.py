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

# Kart benzeri sayilari bulan regex.
# 13-19 haneli sayilari ve 16 haneli bosluklu/tireli bicimleri arar.
CARD_CANDIDATE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9_-])(?<![0-9][ -])"
    r"(?:[0-9]{13,19}|[0-9]{4}(?:[ -][0-9]{4}){3})"
    r"(?![A-Za-z0-9_-]|[ -][0-9])"
)


def passes_luhn(digits: str) -> bool:
    """Sayinin Luhn kontrolunu gecip gecmedigini belirler."""

    if not (13 <= len(digits) <= 19
            and digits.isascii() and digits.isdigit()):
        return False

    # Tum basamaklari ayni olan anlamsiz sayilari ele.
    if len(set(digits)) == 1:
        return False

    total = 0

    for index, char in enumerate(reversed(digits)):
        digit = int(char)

        if index % 2 == 1:
            digit *= 2
            if digit > 9:
                digit -= 9

        total += digit

    return total % 10 == 0


def analyze_card_candidates(text: str) -> dict[str, int]:
    """Luhn kontrolu oncesi ve sonrasi aday sayilarini hesaplar.

    Ham kart benzeri numaralari dondurmez.
    """
    candidates = list(CARD_CANDIDATE_PATTERN.finditer(text))

    accepted = sum(
        passes_luhn(re.sub(r"[ -]", "", match.group()))
        for match in candidates
    )

    return {
        "candidate_count": len(candidates),
        "accepted_count": accepted,
        "rejected_count": len(candidates) - accepted,
    }


def detect_card_like(text: str) -> list[Finding]:
    """Kart benzeri sayilari sayar; tam numaralari saklamaz."""

    count = 0

    for match in CARD_CANDIDATE_PATTERN.finditer(text):
        digits = re.sub(r"[ -]", "", match.group())

        if passes_luhn(digits):
            count += 1

    if count == 0:
        return []

    return [
        Finding(
            rule_id="R003",
            rule_name="Kart benzeri sayi tespiti",
            finding_type="CARD_LIKE",
            finding_count=count,
            severity="HIGH",
            reason=f"Belgede {count} kart numarasi benzeri sayi bulundu.",
        )
    ]

SECRET_KEYWORD_PATTERN = re.compile(
    r"\b(?:SECRET|CONFIDENTIAL|INTERNAL)\b",
    re.IGNORECASE
)


def detect_secret_keywords(text: str) -> list[Finding]:
    """Dokumandaki gizlilik anahtar kelimelerini tespit eder."""

    matches = SECRET_KEYWORD_PATTERN.findall(text)

    if not matches:
        return []

    return [
        Finding(
            rule_id="R004",
            rule_name="Gizlilik anahtar kelimesi tespiti",
            finding_type="SECRET_KEYWORD",
            finding_count=len(matches),
            severity="MEDIUM",
            reason=(
                f"Belgede {len(matches)} gizlilik "
                "anahtar kelimesi bulundu."
            ),
        )
    ]

def mask_email(email: str) -> str:
    """E-posta adresinin kullanici kismini gizler."""
    local, separator, domain = email.partition("@")

    if not separator or not local or not domain:
        return "***"

    return f"{local[0]}***@{domain}"


def mask_card_number(value: str) -> str:
    """Kart benzeri sayinin yalnizca son 4 hanesini gosterir."""
    digits = re.sub(r"[ -]", "", value)

    if not (
        13 <= len(digits) <= 19
        and digits.isascii()
        and digits.isdigit()
    ):
        return "****"

    return f"**** **** **** {digits[-4:]}"


def mask_phone_number(value: str) -> str:
    """Telefon numarasinin yalnizca son 4 hanesini gosterir."""
    digits = re.sub(r"\D", "", value)

    if len(digits) < 4:
        return "***"

    return f"*** *** {digits[-4:]}"


def mask_sensitive_text(text: str) -> str:
    """Gosterim amaciyla hassas veri kaliplarini maskeler."""
    text = EMAIL_PATTERN.sub(
        lambda match: mask_email(match.group()), text
    )

    text = PHONE_PATTERN.sub(
        lambda match: mask_phone_number(match.group()), text
    )

    text = CARD_CANDIDATE_PATTERN.sub(
        lambda match: mask_card_number(match.group()), text
    )

    return text

def scan_document(document: Document) -> list[Finding]:
    """Dokumandaki hassas veri turlerini tespit eder."""

    findings: list[Finding] = []

    findings.extend(detect_emails(document.text))
    findings.extend(detect_phones(document.text))
    findings.extend(detect_card_like(document.text))
    findings.extend(detect_secret_keywords(document.text))

    return findings
