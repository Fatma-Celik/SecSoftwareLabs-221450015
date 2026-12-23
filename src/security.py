"""Dosya güvenliği kontrolleri: izinli klasör, uzantı ve boyut."""

from pathlib import Path

BASE_DIR = Path("data/documents").resolve()
ALLOWED_EXTENSIONS = {".txt", ".csv", ".json"}
MAX_FILE_SIZE = 2 * 1024 * 1024  # 2 MB
UPLOAD_PREFIX = "yuklenen_"


class SecurityError(Exception):
    """Güvenlik kontrolünden geçemeyen dosya istekleri için hata."""


class UnsupportedFileTypeError(SecurityError):
    """İzin verilmeyen dosya türü."""


class FileTooLargeError(SecurityError):
    """Boyut sınırını aşan dosya."""


def validate_path(filename: str) -> Path:
    """İstenen dosyanın güvenli olduğunu doğrular ve gerçek yolunu döndürür."""
    istenen = BASE_DIR / filename
    yol = istenen.resolve()

    # 1. Klasör dışına çıkma (path traversal ve mutlak yol)
    if not yol.is_relative_to(BASE_DIR):
        raise SecurityError("Dosya izin verilen klasörün dışında")

    # 2. Sembolik bağlantı (symlink)
    if istenen.is_symlink():
        raise SecurityError("Sembolik bağlantılar kabul edilmiyor")

    # 3. Dosya var mı
    if not yol.is_file():
        raise FileNotFoundError("Dosya bulunamadı")

    # 4. Uzantı
    if yol.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError("Bu dosya türü desteklenmiyor")

    # 5. Boyut
    if yol.stat().st_size > MAX_FILE_SIZE:
        raise FileTooLargeError("Dosya boyutu sınırı aşıyor")

    return yol


def save_upload(dosya_adi: str, icerik: bytes) -> str:
    """Yüklenen dosyayı güvenli bir adla tarama klasörüne kaydeder, yeni adını döndürür."""
    temiz_ad = Path(dosya_adi).name
    if not temiz_ad or temiz_ad.startswith("."):
        raise SecurityError("Geçersiz dosya adı")
    if Path(temiz_ad).suffix.lower() not in ALLOWED_EXTENSIONS:
        raise UnsupportedFileTypeError("Bu dosya türü desteklenmiyor")
    if len(icerik) > MAX_FILE_SIZE:
        raise FileTooLargeError("Dosya boyutu sınırı aşıyor")

    kok, uzanti = Path(temiz_ad).stem, Path(temiz_ad).suffix
    hedef = BASE_DIR / f"{UPLOAD_PREFIX}{temiz_ad}"
    sayac = 1
    while hedef.exists():
        hedef = BASE_DIR / f"{UPLOAD_PREFIX}{kok}_{sayac}{uzanti}"
        sayac += 1

    hedef.write_bytes(icerik)
    return hedef.name