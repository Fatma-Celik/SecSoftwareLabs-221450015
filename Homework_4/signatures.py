SQLI_PATTERNS = [
    "or 1=1",
    "union select",
    "or '1'='1",
    "admin' --",
    "drop table"  
]

XSS_PATTERNS = [
    "<script",
    "javascript:",
    "onload=",
    "onerror="  
]

TRAVERSAL_PATTERNS = [
    "../",
    "..\\",
    "/etc/passwd", 
    "..%2f"
]