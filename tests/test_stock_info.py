import os
import shutil
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from core.cache_manager import CacheManager
from market.stock_info import StockInfo


class StockInfoStubClient:
    def __init__(self):
        self.query_trade_dates_calls = []
        self.query_stock_basic_calls = []
        self.query_history_calls = []
        self.enter_count = 0
        self.exit_count = 0

    def __enter__(self):
        self.enter_count += 1
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.exit_count += 1
        return None

    def query_trade_dates(self, start_date, end_date):
        self.query_trade_dates_calls.append((start_date, end_date))
        if start_date == end_date == "2026-03-08":
            return [{"calendar_date": "2026-03-08", "is_trading_day": "0"}]
        if start_date <= "2026-03-07" <= end_date:
            return [{"calendar_date": "2026-03-07", "is_trading_day": "1"}]
        if start_date <= "2026-03-06" <= end_date:
            return [{"calendar_date": "2026-03-06", "is_trading_day": "1"}]
        return []

    def query_stock_basic(self, code=None):
        self.query_stock_basic_calls.append(code)
        if code == "sh.600000":
            return [
                {
                    "code": "sh.600000",
                    "code_name": "浦发银行",
                    "ipoDate": "1999-11-10",
                    "outDate": "",
                    "type": "1",
                    "status": "1",
                }
            ]
        return []

    def query_history_k_data_plus(
        self, code, start_date, end_date, frequency="d", adjustflag="3"
    ):
        self.query_history_calls.append(
            (code, start_date, end_date, frequency, adjustflag)
        )
        return [
            {
                "date": "2026-03-07",
                "code": code,
                "open": "10.00",
                "high": "10.50",
                "low": "9.90",
                "close": "10.30",
                "preclose": "10.00",
                "volume": "123456",
                "amount": "987654321.0",
                "adjustflag": adjustflag,
                "turn": "1.23",
                "tradestatus": "1",
                "pctChg": "3.00",
                "isST": "0",
            }
        ]

    def query_stock_industry(self, code, date=None):
        return {
            "code": code,
            "industry": "银行",
            "industryClassification": "申万",
            "updateDate": date or "2026-03-07",
        }


def _prepare_cache(temp_dir):
    os.environ["DATA_DIR"] = temp_dir
    manager = CacheManager()
    conn = manager._connect()
    cursor = conn.cursor()
    rows = [
        ("sh.600000", "浦发银行", "sh", "stock", "银行", "1999-11-10", "2026-03-07"),
        ("sh.600036", "招商银行", "sh", "stock", "银行", "2002-04-09", "2026-03-07"),
        ("sz.000001", "平安银行", "sz", "stock", "银行", "1991-04-03", "2026-03-07"),
    ]
    cursor.executemany(
        """
        INSERT OR REPLACE INTO stock_basics
        (code, name, market, type, industry, list_date, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """,
        rows,
    )
    conn.commit()
    conn.close()
    return manager


def test_query_stock_candidates_for_partial_name():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    try:
        _prepare_cache(temp_dir)
        stock_info = StockInfo()
        result = stock_info.resolve_query("银行")

        assert result["mode"] == "candidates"
        assert len(result["candidates"]) == 3
        assert result["candidates"][0]["code"] == "sh.600000"
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_format_stock_info_includes_previous_trading_day_quote():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    client = StockInfoStubClient()
    try:
        _prepare_cache(temp_dir)
        with patch("market.stock_info.BaostockClient", return_value=client):
            stock_info = StockInfo()
            output = stock_info.format_stock_info(
                "sh.600000", reference_date="2026-03-08"
            )

        assert "当前行情 (上个交易日 2026-03-07)" in output
        assert "最新价: 10.30" in output
        assert "涨跌幅: +3.00%" in output
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_get_stock_info_uses_single_baostock_session_for_quote_and_industry():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    client = StockInfoStubClient()
    try:
        manager = _prepare_cache(temp_dir)
        conn = manager._connect()
        cursor = conn.cursor()
        cursor.execute("UPDATE stock_basics SET industry = '' WHERE code = 'sh.600000'")
        conn.commit()
        conn.close()

        with (
            patch("market.stock_info.BaostockClient", return_value=client),
            patch("core.cache_manager.BaostockClient", return_value=client),
        ):
            stock_info = StockInfo()
            result = stock_info.get_stock_info("sh.600000", reference_date="2026-03-08")

        assert result is not None
        assert result["industry"] == "银行"
        assert client.enter_count == 1
        assert client.exit_count == 1
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


if __name__ == "__main__":
    test_query_stock_candidates_for_partial_name()
    print("✓ test_query_stock_candidates_for_partial_name passed")
    test_format_stock_info_includes_previous_trading_day_quote()
    print("✓ test_format_stock_info_includes_previous_trading_day_quote passed")
    test_get_stock_info_uses_single_baostock_session_for_quote_and_industry()
    print(
        "✓ test_get_stock_info_uses_single_baostock_session_for_quote_and_industry passed"
    )
