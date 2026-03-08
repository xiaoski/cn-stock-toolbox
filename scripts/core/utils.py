import os
from datetime import datetime, timedelta
from typing import Optional


def get_data_dir() -> str:
    data_dir = os.environ.get("DATA_DIR")
    if data_dir:
        os.makedirs(data_dir, exist_ok=True)
        return data_dir

    script_dir = os.path.dirname(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    )
    data_dir = os.path.join(script_dir, "data")
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def get_db_path() -> str:
    return os.path.join(get_data_dir(), "portfolio.db")


def format_date(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d")


def parse_date(date_str: str) -> Optional[datetime]:
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except ValueError:
        return None


def get_default_start_date(days: int = 60) -> str:
    return format_date(datetime.now() - timedelta(days=days))


def get_default_end_date() -> str:
    return format_date(datetime.now())


def get_market_display(market: str) -> str:
    display = {"sh": "上海", "sz": "深圳", "bj": "北京"}
    return display.get(market, market)


def get_type_display(stock_type: str) -> str:
    display = {"stock": "股票", "etf": "ETF"}
    return display.get(stock_type, stock_type)
