import os
import shutil
import sys
import tempfile
from datetime import datetime
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from core.cache_manager import CacheManager


class StubBaostockClient:
    def __init__(self):
        self.query_stock_basic_calls = []
        self.query_stock_industry_calls = []
        self.query_trade_dates_calls = []
        self.query_all_stock_calls = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return None

    def query_trade_dates(self, start_date, end_date):
        self.query_trade_dates_calls.append((start_date, end_date))
        return [{"calendar_date": "2026-03-06", "is_trading_day": "1"}]

    def query_stock_basic(self, code=None):
        self.query_stock_basic_calls.append(code)
        if code:
            return [
                {
                    "code": code,
                    "code_name": "Stub Name",
                    "ipoDate": "2020-01-01",
                    "outDate": "",
                    "type": "1",
                    "status": "1",
                }
            ]
        return [
            {
                "code": "sh.600000",
                "code_name": "浦发银行",
                "ipoDate": "1999-11-10",
                "outDate": "",
                "type": "1",
                "status": "1",
            },
            {
                "code": "sz.159001",
                "code_name": "ETF样例",
                "ipoDate": "2010-01-01",
                "outDate": "",
                "type": "2",
                "status": "1",
            },
        ]

    def query_stock_industry(self, code, date=None):
        self.query_stock_industry_calls.append((code, date))
        return {
            "code": code,
            "industry": "银行",
            "industryClassification": "申万",
            "updateDate": date or "2026-03-06",
        }

    def query_all_stock(self, date=None):
        self.query_all_stock_calls.append(date)
        return [
            {"code": "sh.600000", "tradeStatus": "1", "code_name": "浦发银行"},
            {"code": "sz.159001", "tradeStatus": "1", "code_name": "ETF样例"},
        ]


def _with_temp_data_dir():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    return temp_dir, original_data_dir


def test_refresh_stock_basics_uses_bulk_basic_query_only():
    temp_dir, original_data_dir = _with_temp_data_dir()
    client = StubBaostockClient()

    try:
        os.environ["DATA_DIR"] = temp_dir

        with patch("core.cache_manager.BaostockClient", return_value=client):
            manager = CacheManager()
            count = manager.refresh_stock_basics()

        assert count == 2
        assert client.query_stock_basic_calls == [None]
        assert client.query_stock_industry_calls == []

        stock = manager.get_stock_by_code("sh.600000")
        assert stock is not None
        assert stock["name"] == "浦发银行"
        assert stock["type"] == "stock"
        assert stock["industry"] == ""

        etf = manager.get_stock_by_code("sz.159001")
        assert etf is not None
        assert etf["type"] == "etf"

        last_refresh = manager._get_last_refresh_time()
        assert isinstance(last_refresh, datetime)
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_get_or_cache_stock_industry_updates_database():
    temp_dir, original_data_dir = _with_temp_data_dir()
    client = StubBaostockClient()

    try:
        os.environ["DATA_DIR"] = temp_dir

        with patch("core.cache_manager.BaostockClient", return_value=client):
            manager = CacheManager()
            manager.refresh_stock_basics()
            result = manager.get_or_cache_stock_industry("sh.600000")

        assert result is not None
        assert result["industry"] == "银行"
        assert result["source"] == "baostock"
        assert client.query_stock_industry_calls == [("sh.600000", "2026-03-06")]

        cached = manager.get_stock_by_code("sh.600000")
        assert cached is not None
        assert cached["industry"] == "银行"
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_refresh_all_industries_updates_all_cached_stocks():
    temp_dir, original_data_dir = _with_temp_data_dir()
    client = StubBaostockClient()

    try:
        os.environ["DATA_DIR"] = temp_dir

        with patch("core.cache_manager.BaostockClient", return_value=client):
            manager = CacheManager()
            manager.refresh_stock_basics()
            count = manager.refresh_all_industries()

        assert count == 2
        assert client.query_stock_industry_calls == [
            ("sh.600000", "2026-03-06"),
            ("sz.159001", "2026-03-06"),
        ]

        stock = manager.get_stock_by_code("sh.600000")
        assert stock is not None
        assert stock["industry"] == "银行"
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_get_or_cache_stock_industry_refetches_invalid_code_like_value():
    temp_dir, original_data_dir = _with_temp_data_dir()
    client = StubBaostockClient()

    try:
        os.environ["DATA_DIR"] = temp_dir

        with patch("core.cache_manager.BaostockClient", return_value=client):
            manager = CacheManager()
            manager.refresh_stock_basics()

            conn = manager._connect()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE stock_basics SET industry = 'sh.600000' WHERE code = 'sh.600000'"
            )
            conn.commit()
            conn.close()

            result = manager.get_or_cache_stock_industry("sh.600000")

        assert result is not None
        assert result["industry"] == "银行"
        assert client.query_stock_industry_calls == [("sh.600000", "2026-03-06")]

        cached = manager.get_stock_by_code("sh.600000")
        assert cached is not None
        assert cached["industry"] == "银行"
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


if __name__ == "__main__":
    test_refresh_stock_basics_uses_bulk_basic_query_only()
    print("✓ test_refresh_stock_basics_uses_bulk_basic_query_only passed")
    test_get_or_cache_stock_industry_updates_database()
    print("✓ test_get_or_cache_stock_industry_updates_database passed")
    test_refresh_all_industries_updates_all_cached_stocks()
    print("✓ test_refresh_all_industries_updates_all_cached_stocks passed")
    test_get_or_cache_stock_industry_refetches_invalid_code_like_value()
    print("✓ test_get_or_cache_stock_industry_refetches_invalid_code_like_value passed")
