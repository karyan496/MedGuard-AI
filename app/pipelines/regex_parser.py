import re
from typing import Optional


def extract_expiry_from_text(text: str) -> Optional[str]:
    """
    Extract an expiry date string from raw OCR text.
    Returns a normalized string like "JAN 2026" or None.
    """
    text = text.upper()

    # Normalize common OCR artifacts
    text = re.sub(r'EXP([A-Z]{3})',  r'EXP \1',  text)
    text = re.sub(r'EXP(\d)',        r'EXP \1',  text)
    text = re.sub(r'EXPDT([A-Z]{3})', r'EXPDT \1', text)
    text = re.sub(r'EXPDT(\d)',      r'EXPDT \1', text)
    text = re.sub(r'[;,\.]', ' ', text)

    # ── Priority 1: Explicit EXP / EXPDT prefix ───────────────────────────
    exp_patterns = [
        r'EXP\s*([A-Z]{3})\s*(20\d{2})',
        r'EXP\s*(0?[1-9]|1[0-2])\s*(20\d{2})',
        r'EXPDT\s*([A-Z]{3})\s*(20\d{2})',
        r'EXPDT\s*(0?[1-9]|1[0-2])\s*(20\d{2})',
        r'EXP\s*([A-Z]{3})\s*(\d{2})',    # 2-digit year fallback
        r'EXPDT\s*([A-Z]{3})\s*(\d{2})',
        r'EXPIRY\s*:\s*([A-Z]{3})\s*(20\d{2})',
        r'USE BEFORE\s*([A-Z]{3})\s*(20\d{2})',
    ]
    for pattern in exp_patterns:
        m = re.search(pattern, text)
        if m:
            month = m.group(1)
            year  = m.group(2)
            if len(year) == 2:
                year = "20" + year
            return f"{month} {year}"

    # ── Priority 2: Month abbreviation + 4-digit year (not near MFD) ─────
    for m in re.finditer(r'([A-Z]{3})\s*(20\d{2})', text):
        context = text[max(0, m.start() - 12):m.start()]
        if "MFD" not in context and "MFG" not in context:
            return f"{m.group(1)} {m.group(2)}"

    # ── Priority 3: Numeric MM/YYYY or MM-YYYY ────────────────────────────
    m = re.search(r'(0?[1-9]|1[0-2])[/\-](20\d{2})', text)
    if m:
        return f"{m.group(1)} {m.group(2)}"

    return None
