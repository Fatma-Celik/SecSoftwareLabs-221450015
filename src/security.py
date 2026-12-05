"""Dosya güvenliği kontrolleri: izinli klasör, uzantı ve boyut."""

from pathlib import Path

BASE_DIR = Path("data/documents").resolve()
ALLOWED_EXTENSIONS = {".txt", ".csv", ".json"}
MAX_FILE_SIZE = 2 * 1024 * 1024 # Aslında 2 MB 

class SecurityError(Exception):
    """Güvenlik kontrolünden geçemeyen dosyalara hata döndüreceğiz"""

def validate_path(filename: str) -> Path:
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
        raise SecurityError("Bu dosya türü desteklenmiyor")

    # 5. Boyut
    if yol.stat().st_size > MAX_FILE_SIZE:
        raise SecurityError("Dosya boyutu sınırı aşıyor")

    return yol