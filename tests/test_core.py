import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.pipelines.regex_parser import extract_expiry_from_text
from app.utils.date_utils import parse_expiry_string, classify_expiry, days_until_expiry
from datetime import datetime


# ── Regex Parser Tests ────────────────────────────────────────────────────

def test_exp_prefix_month_abbr():
    assert extract_expiry_from_text("EXP JAN 2026") == "JAN 2026"

def test_exp_prefix_numeric_month():
    assert extract_expiry_from_text("EXP 01 2026") == "01 2026"

def test_expdt_prefix():
    assert extract_expiry_from_text("EXPDT MAR 2027") == "MAR 2027"

def test_use_before():
    assert extract_expiry_from_text("USE BEFORE FEB 2025") == "FEB 2025"

def test_two_digit_year():
    assert extract_expiry_from_text("EXP DEC 26") == "DEC 2026"

def test_mfd_not_picked():
    # Should NOT pick MFD date
    result = extract_expiry_from_text("MFD JAN 2023 EXP DEC 2025")
    assert result == "DEC 2025"

def test_no_expiry():
    assert extract_expiry_from_text("PARACETAMOL 500MG BATCH B001") is None

def test_noisy_ocr():
    assert extract_expiry_from_text("EXP;JAN.2026") == "JAN 2026"

def test_concatenated_exp():
    assert extract_expiry_from_text("EXPJAN2026") == "JAN 2026"


# ── Date Utils Tests ───────────────────────────────────────────────────────

def test_parse_month_abbr():
    d = parse_expiry_string("JAN 2026")
    assert d is not None
    assert d.year == 2026
    assert d.month == 1

def test_classify_expired():
    past = datetime(2020, 1, 1)
    assert classify_expiry(past) == "EXPIRED"

def test_classify_safe():
    future = datetime(2030, 1, 1)
    assert classify_expiry(future) == "SAFE"

def test_classify_near_expiry():
    from datetime import timedelta
    soon = datetime.today() + timedelta(days=30)
    assert classify_expiry(soon) == "NEAR_EXPIRY"

def test_classify_none():
    assert classify_expiry(None) == "UNKNOWN"


if __name__ == "__main__":
    tests = [
        test_exp_prefix_month_abbr,
        test_exp_prefix_numeric_month,
        test_expdt_prefix,
        test_use_before,
        test_two_digit_year,
        test_mfd_not_picked,
        test_no_expiry,
        test_noisy_ocr,
        test_concatenated_exp,
        test_parse_month_abbr,
        test_classify_expired,
        test_classify_safe,
        test_classify_near_expiry,
        test_classify_none,
    ]
    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"  ✅ {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  ❌ {t.__name__}: {e}")
            failed += 1
    print(f"\n{passed}/{passed+failed} tests passed")
