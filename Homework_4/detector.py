from signatures import SQLI_PATTERNS, XSS_PATTERNS, TRAVERSAL_PATTERNS

def detect_sqli(normalized_url):
    for pattern in SQLI_PATTERNS:
        if pattern in normalized_url:
            return True
    return False

def detect_xss(normalized_url):
    for pattern in XSS_PATTERNS:
        if pattern in normalized_url:
            return True
    return False

def detect_traversal(normalized_url):
    for pattern in TRAVERSAL_PATTERNS:
        if pattern in normalized_url:
            return True
    return False

def detect_attack(normalized_url):
    """
    Verilen URL içerisinde imzalara göre saldırı tespiti yapar.
    Saldırı türünü ve severity bilgisini tuple olarak döner.
    """
    if not normalized_url:
        return "NONE", "NONE"

    if detect_sqli(normalized_url):
        return "SQL_INJECTION", "HIGH"
    
    if detect_xss(normalized_url):
        return "XSS", "HIGH"
    
    if detect_traversal(normalized_url):
        return "PATH_TRAVERSAL", "MEDIUM"
        
    return "NONE", "NONE"