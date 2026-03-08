import sys
import os
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from core.utils import (
    format_date,
    parse_date,
    get_default_start_date,
    get_default_end_date,
    get_market_display,
    get_type_display,
)


def test_format_date():
    dt = datetime(2024, 1, 15)
    assert format_date(dt) == "2024-01-15"


def test_parse_date():
    dt = parse_date("2024-01-15")
    assert dt is not None
    assert dt.year == 2024
    assert dt.month == 1
    assert dt.day == 15

    assert parse_date("invalid-date") is None


def test_get_default_start_date():
    result = get_default_start_date(60)
    assert isinstance(result, str)
    assert len(result) == 10

    dt = parse_date(result)
    assert dt is not None

    expected = datetime.now() - timedelta(days=60)
    assert abs((dt - expected).days) <= 1


def test_get_default_end_date():
    result = get_default_end_date()
    assert isinstance(result, str)
    assert len(result) == 10

    dt = parse_date(result)
    assert dt is not None

    expected = datetime.now()
    assert abs((dt - expected).days) <= 1


def test_get_market_display():
    assert get_market_display("sh") == "上海"
    assert get_market_display("sz") == "深圳"
    assert get_market_display("bj") == "北京"
    assert get_market_display("unknown") == "unknown"


def test_get_type_display():
    assert get_type_display("stock") == "股票"
    assert get_type_display("etf") == "ETF"
    assert get_type_display("unknown") == "unknown"


if __name__ == "__main__":
    test_format_date()
    print("✓ test_format_date passed")

    test_parse_date()
    print("✓ test_parse_date passed")

    test_get_default_start_date()
    print("✓ test_get_default_start_date passed")

    test_get_default_end_date()
    print("✓ test_get_default_end_date passed")

    test_get_market_display()
    print("✓ test_get_market_display passed")

    test_get_type_display()
    print("✓ test_get_type_display passed")

    print("\n✅ All tests passed!")
