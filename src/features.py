"""Dokumanlardan makine ogrenmesi icin sayisal ozellikler cikarir.

Ozellikler yalnizca Document icerigi ve kural motorunun bulgularindan
hesaplanir. Etiket (label), sablon (template_id), senaryo veya dosya adi
modele verilmez; boylece hedef bilgisinin sizmasi onlenir.
"""

from collections import Counter
from collections.abc import Iterable

import pandas as pd

from src.models import Document
from src.rules import analyze_card_candidates, scan_document

# Model egitiminde ve tahminde daima ayni sutun sirasi kullanilir.
FEATURE_NAMES = (
    "email_count",
    "phone_count",
    "card_count",
    "keyword_count",
    "finding_type_count",
    "card_candidate_count",
    "card_rejected_count",
    "char_count",
    "word_count",
    "line_count",
    "digit_count",
    "digit_ratio",
    "file_size_bytes",
    "file_type_txt",
    "file_type_csv",
    "file_type_json",
)

_COUNT_NAMES = {
    "EMAIL": "email_count",
    "PHONE": "phone_count",
    "CARD_LIKE": "card_count",
    "SECRET_KEYWORD": "keyword_count",
}
_SUPPORTED_TYPES = ("txt", "csv", "json")


def extract_features(document: Document) -> dict[str, int | float]:
    """Bir Document nesnesini sabit sutunlu, sayisal ozelliklere cevirir.

    Hassas eslesmelerin ham degerleri ve belge metni sonuc sozlugune girmez.
    """
    if not isinstance(document, Document):
        raise TypeError("extract_features bir Document nesnesi bekler.")
    if not isinstance(document.text, str):
        raise ValueError("Document.text metin olmali.")
    if (
        not isinstance(document.size, int)
        or isinstance(document.size, bool)
        or document.size < 0
    ):
        raise ValueError("Document.size sifir veya pozitif tam sayi olmali.")
    if not isinstance(document.file_type, str):
        raise ValueError("Document.file_type metin olmali.")

    file_type = document.file_type.lower().lstrip(".")
    if file_type not in _SUPPORTED_TYPES:
        raise ValueError("Desteklenmeyen belge turu: txt, csv veya json olmali.")

    counts: Counter[str] = Counter()
    for finding in scan_document(document):
        if finding.finding_type in _COUNT_NAMES:
            counts[finding.finding_type] += finding.finding_count

    text = document.text
    char_count = len(text)
    digit_count = sum(char.isdigit() for char in text)
    cards = analyze_card_candidates(text)

    feature_values: dict[str, int | float] = {
        "email_count": counts["EMAIL"],
        "phone_count": counts["PHONE"],
        "card_count": counts["CARD_LIKE"],
        "keyword_count": counts["SECRET_KEYWORD"],
        "finding_type_count": sum(counts[kind] > 0 for kind in _COUNT_NAMES),
        "card_candidate_count": cards["candidate_count"],
        "card_rejected_count": cards["rejected_count"],
        "char_count": char_count,
        "word_count": len(text.split()),
        "line_count": len(text.splitlines()),
        "digit_count": digit_count,
        "digit_ratio": digit_count / char_count if char_count else 0.0,
        "file_size_bytes": document.size,
        "file_type_txt": int(file_type == "txt"),
        "file_type_csv": int(file_type == "csv"),
        "file_type_json": int(file_type == "json"),
    }
    return {name: feature_values[name] for name in FEATURE_NAMES}


def build_feature_matrix(documents: Iterable[Document]) -> pd.DataFrame:
    """Dokuman koleksiyonundan egitim/tahmin icin Pandas matrisi olusturur.

    Bos liste icin bile sabit sutunlar korunur. Label'lar bu fonksiyonun
    disinda, dosya adiyla eslestirilerek ayrica tutulmalidir.
    """
    return pd.DataFrame(
        (extract_features(document) for document in documents),
        columns=FEATURE_NAMES,
    )
