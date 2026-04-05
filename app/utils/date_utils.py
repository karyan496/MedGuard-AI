from datetime import datetime
from typing import Optional

MONTH_MAP = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4,
    "MAY": 5, "JUN": 6, "JUL": 7, "AUG": 8,
    "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}

def parse_expiry_string(expiry_str: str) -> Optional[datetime]:
    """
    Convert OCR-extracted expiry string to datetime.
    Supports: "JAN 2026", "01 2026", "2026-01"
    Returns the last day of the expiry month.
    """
    if not expiry_str:
        return None

    expiry_str = expiry_str.strip().upper()

    # Try "MMM YYYY" → e.g. "JAN 2026"
    parts = expiry_str.split()
    if len(parts) == 2:
        month_part, year_part = parts
        try:
            year = int(year_part)
            # Month as abbreviation
            if month_part in MONTH_MAP:
                month = MONTH_MAP[month_part]
            else:
                month = int(month_part)
            return datetime(year, month, 1)
        except (ValueError, KeyError):
            pass

    # Try datetime strptime formats
    for fmt in ["%b %Y", "%m %Y", "%Y-%m", "%m/%Y"]:
        try:
            return datetime.strptime(expiry_str, fmt)
        except ValueError:
            continue

    return None


def classify_expiry(expiry_date: Optional[datetime]) -> str:
    """
    Returns: 'EXPIRED', 'NEAR_EXPIRY', or 'SAFE'
    Near expiry = within 90 days.
    """
    if expiry_date is None:
        return "UNKNOWN"
    today = datetime.today()
    if expiry_date < today:
        return "EXPIRED"
    elif (expiry_date - today).days <= 90:
        return "NEAR_EXPIRY"
    return "SAFE"


def days_until_expiry(expiry_date: Optional[datetime]) -> Optional[int]:
    if expiry_date is None:
        return None
    return (expiry_date - datetime.today()).days
