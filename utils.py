import unicodedata
import re

def normalize_term(s: str) -> str:
    s = s.strip().lower().strip()
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = re.sub(r"\s+", " ", s)  
    s = re.sub(r'[\s\-,\.;:!?]+$', '', s)    
    return s