from urllib.parse import unquote
import re

def normalize(url_value):
    if not url_value or not isinstance(url_value, str):
        return ""
    
    try:
        decoded = unquote(url_value)
        
        lowered = decoded.lower()
        
        normalized = re.sub(r'\s+', ' ', lowered).strip()
        
        return normalized
    except Exception:
        return ""