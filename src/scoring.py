"""DLP bulgularindan aciklanabilir ve deterministik risk puani hesaplar."""

from collections import Counter
from src.models import Document, Finding, ScanResult
from src.rules import scan_document

# Egitim projesi icin secilmis baslangic politikasi.
# Degerler hocanin verdigi zorunlu puanlar degildir.
RISK_WEIGHTS = {
    "EMAIL": 10,
    "PHONE": 15,
    "CARD_LIKE": 35,
    "SECRET_KEYWORD": 20,
}
MAX_COUNT_PER_TYPE = 3
MULTI_TYPE_BONUS = 15


def calculate_risk(findings: list[Finding]) -> dict[str, int | str]:
    """Finding listesinden 0-100 risk puani ve DLP karari olusturur.

    - Her tur icin sayi en fazla 3 kez puana katilir.
    - Iki veya daha cok farkli tur varsa 15 ek puan verilir.
    - Ham hassas veriler aciklamaya veya sonuca eklenmez.
    """
    counts: Counter[str] = Counter()
    for finding in findings:
        if finding.finding_type not in RISK_WEIGHTS:
            raise ValueError("Desteklenmeyen bulgu turu")
        if (
            not isinstance(finding.finding_count, int)
            or isinstance(finding.finding_count, bool)
            or finding.finding_count <= 0
        ):
            raise ValueError("Bulgu sayisi pozitif tam sayi olmali")
        counts[finding.finding_type] += finding.finding_count

    points = 0
    explanations = []
    for finding_type in RISK_WEIGHTS:
        if finding_type not in counts:
            continue
        total_count = counts[finding_type]
        scored_count = min(total_count, MAX_COUNT_PER_TYPE)
        subtotal = scored_count * RISK_WEIGHTS[finding_type]
        points += subtotal
        explanations.append(
            f"{finding_type}: {total_count} bulgu "
            f"(puana katilan {scored_count} x {RISK_WEIGHTS[finding_type]} = {subtotal})"
        )

    if len(counts) >= 2:
        points += MULTI_TYPE_BONUS
        explanations.append(f"birden fazla veri turu: +{MULTI_TYPE_BONUS}")

    score = min(100, points)
    if score < 30:
        level, decision = "LOW", "ALLOW"
    elif score < 70:
        level, decision = "MEDIUM", "REVIEW"
    else:
        level, decision = "HIGH", "QUARANTINE"

    reason = (
        "; ".join(explanations) + f". Nihai skor: {score}/100."
        if explanations
        else "Hassas veri bulgusu yok. Nihai skor: 0/100."
    )
    return {
        "risk_score": score,
        "risk_level": level,
        "decision": decision,
        "decision_reason": reason,
    }


def assess_document(document: Document) -> ScanResult:
    """Belgeyi tarar ve ortak ScanResult modelinde risk sonucunu dondurur.

    Karantina dosyasini tasimaz; bu islem API/karantina modulune aittir.
    ML tahmini bu adimda yoktur, sonraki is paketinde eklenecektir.
    """
    findings = scan_document(document)
    assessment = calculate_risk(findings)
    return ScanResult(
        filename=document.filename,
        findings=findings,
        **assessment,
    )
