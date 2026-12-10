from __future__ import annotations

import csv
import io
import json
from pathlib import Path

from src.models import Document

SUPPORTED_TYPES = ("txt", "csv", "json")



# Hatalar
# --------------
class ParseError(Exception):
    """Dosya okunamadığında fırlatılan temel hata."""

    code = "PARSE_ERROR"

    def __init__(self, filename: str, reason: str):
        self.filename = filename
        self.reason = reason
        super().__init__(f"{filename}: {reason}")


class UnsupportedFileTypeError(ParseError):
    code = "UNSUPPORTED_TYPE"


class EmptyFileError(ParseError):
    code = "EMPTY_FILE"


class FileEncodingError(ParseError):
    code = "ENCODING_ERROR"


class InvalidCsvError(ParseError):
    code = "INVALID_CSV"


class InvalidJsonError(ParseError):
    code = "INVALID_JSON"


class ContentMismatchError(ParseError):
    """Uzantı ile içerik uyuşmuyor (ör. .txt uzantılı PNG, .csv uzantılı JSON)."""

    code = "CONTENT_MISMATCH"


# Bilinen ikili dosya türlerinin ilk baytları ("magic bytes").
BINARY_SIGNATURES = {
    b"\x89PNG": "PNG resmi",
    b"%PDF": "PDF belgesi",
    b"PK\x03\x04": "ZIP arşivi (docx/xlsx olabilir)",
    b"\xff\xd8\xff": "JPEG resmi",
    b"GIF8": "GIF resmi",
}


def check_content_matches_type(filename: str, file_type: str, data: bytes) -> None:
    """İçeriğin uzantıyla uyuştuğunu kontrol eder; uyuşmazsa ContentMismatchError."""
    for signature, kind in BINARY_SIGNATURES.items():
        if data.startswith(signature):
            raise ContentMismatchError(
                filename, f"Uzantı .{file_type} ama içerik bir {kind}."
            )


# Yardımcılar
# -----------
def get_file_type(filename: str) -> str:
    """Dosya uzantısını küçük harfle ve noktasız döndürür ('a.TXT' -> 'txt')."""
    return Path(filename).suffix.lower().lstrip(".")


def decode_bytes(filename: str, data: bytes) -> str:
    """Baytları metne çevirir.

    Önce UTF-8 (BOM'lu ya da BOM'suz), olmazsa Windows Türkçe (cp1254) denenir.
    NUL baytı içeren dosyalar ikili (binary) kabul edilir ve reddedilir.
    """
    if b"\x00" in data:
        raise FileEncodingError(filename, "Dosya metin değil, ikili (binary) veri içeriyor.")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        pass
    try:
        return data.decode("cp1254")
    except UnicodeDecodeError:
        raise FileEncodingError(filename, "Dosya UTF-8 ya da cp1254 olarak çözülemedi.") from None


def _csv_to_text(filename: str, text: str) -> str:
    """CSV'yi doğrular ve her satırı 'sütun: değer | sütun: değer' metnine çevirir."""
    stripped = text.lstrip()
    if stripped[:1] in ("{", "["):
        try:
            json.loads(stripped)
        except (json.JSONDecodeError, RecursionError):
            pass
        else:
            raise ContentMismatchError(filename, "Uzantı .csv ama içerik JSON.")

    try:
        rows = list(csv.reader(io.StringIO(text), strict=True))
    except csv.Error as exc:
        raise InvalidCsvError(filename, f"CSV okunamadı: {exc}") from None

    rows = [row for row in rows if any(cell.strip() for cell in row)]
    if not rows:
        raise EmptyFileError(filename, "CSV dosyasında satır yok.")

    header = [cell.strip() for cell in rows[0]]
    if any(not name for name in header):
        raise InvalidCsvError(filename, "Başlık satırında boş sütun adı var.")

    lines = []
    for line_no, row in enumerate(rows[1:], start=2):
        if len(row) != len(header):
            raise InvalidCsvError(
                filename,
                f"{line_no}. satırda {len(row)} sütun var, başlıkta {len(header)} sütun var.",
            )
        lines.append(" | ".join(f"{k}: {v}" for k, v in zip(header, row) if v.strip()))
    return "\n".join([" | ".join(header), *lines])


def _flatten_json(value, prefix: str = "") -> list[str]:
    """İç içe JSON'u 'yol: değer' satırlarına düzleştirir."""
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            lines.extend(_flatten_json(item, f"{prefix}.{key}" if prefix else str(key)))
        return lines
    if isinstance(value, list):
        lines = []
        for index, item in enumerate(value):
            lines.extend(_flatten_json(item, f"{prefix}[{index}]"))
        return lines
    if value is None:
        return []
    if isinstance(value, bool):
        value = "true" if value else "false"
    return [f"{prefix}: {value}" if prefix else str(value)]


def _json_to_text(filename: str, text: str) -> str:
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise InvalidJsonError(
            filename, f"Geçersiz JSON ({exc.lineno}. satır, {exc.colno}. sütun): {exc.msg}"
        ) from None
    except RecursionError:
        raise InvalidJsonError(filename, "JSON çok derin iç içe.") from None
    return "\n".join(_flatten_json(payload))



# Dış arayüz
# --------------------------

def parse_bytes(filename: str, data: bytes) -> Document:
    """Bellekteki dosya içeriğini Document'a çevirir (ör. API'ye yüklenen dosya)."""
    file_type = get_file_type(filename)
    if file_type not in SUPPORTED_TYPES:
        raise UnsupportedFileTypeError(
            filename, f"'.{file_type}' desteklenmiyor. Desteklenenler: {', '.join(SUPPORTED_TYPES)}."
        )
    if not data.strip():
        raise EmptyFileError(filename, "Dosya boş.")

    check_content_matches_type(filename, file_type, data)
    
    raw_text = decode_bytes(filename, data).replace("\r\n", "\n").replace("\r", "\n")

    if file_type == "csv":
        text = _csv_to_text(filename, raw_text)
    elif file_type == "json":
        text = _json_to_text(filename, raw_text)
    else:
        text = raw_text

    return Document(filename=filename, file_type=file_type, text=text, size=len(data))


def parse_file(path: str | Path) -> Document:
    """Diskteki bir dosyayı okuyup Document'a çevirir."""
    path = Path(path)
    if not path.is_file():
        raise ParseError(path.name, "Dosya bulunamadı.")
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ParseError(path.name, f"Dosya okunamadı: {exc.strerror}") from None
    return parse_bytes(path.name, data)


def parse_directory(directory: str | Path) -> tuple[list[Document], list[ParseError]]:
    """Klasördeki tüm dosyaları okur. Bozuk dosyalar işlemi durdurmaz, hata listesine eklenir."""
    directory = Path(directory)
    documents: list[Document] = []
    errors: list[ParseError] = []
    for path in sorted(p for p in directory.iterdir() if p.is_file()):
        if path.name.startswith("."):  # .gitkeep gibi gizli dosyalar
            continue
        try:
            documents.append(parse_file(path))
        except ParseError as exc:
            errors.append(exc)
    return documents, errors