from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from core.baostock_client import BaostockClient
from core.utils import format_date, get_default_start_date, get_default_end_date


class TradingDayQuery:
    def __init__(self):
        pass

    def is_trading_day(self, date: Optional[str] = None) -> Optional[bool]:
        if date is None:
            date = format_date(datetime.now())

        start_date = date
        end_date = date

        with BaostockClient() as client:
            result = client.query_trade_dates(start_date, end_date)
            if result:
                return result[0]["is_trading_day"] == "1"

        return None

    def get_trading_days(
        self, start_date: Optional[str] = None, end_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        if start_date is None:
            start_date = get_default_start_date(30)
        if end_date is None:
            end_date = get_default_end_date()

        with BaostockClient() as client:
            return client.query_trade_dates(start_date, end_date)

    def get_previous_trading_day(self, date: Optional[str] = None) -> Optional[str]:
        if date is None:
            date = format_date(datetime.now())

        try:
            dt = datetime.strptime(date, "%Y-%m-%d")
            start_date = format_date(dt - timedelta(days=30))
            end_date = format_date(dt - timedelta(days=1))

            trading_days = self.get_trading_days(start_date, end_date)
            trading_days = [d for d in trading_days if d["is_trading_day"] == "1"]

            if trading_days:
                return trading_days[-1]["calendar_date"]
        except ValueError:
            pass

        return None

    def format_trading_day(self, date: Optional[str] = None) -> str:
        is_trading = self.is_trading_day(date)

        if is_trading is None:
            check_date = date if date else format_date(datetime.now())
            return f"无法查询 {check_date} 的交易日信息"

        check_date = date if date else format_date(datetime.now())
        status = "交易日" if is_trading else "非交易日"

        lines = []
        lines.append("=" * 60)
        lines.append("交易日查询")
        lines.append("=" * 60)
        lines.append(f"日期: {check_date}")
        lines.append(f"状态: {status}")

        prev_day = self.get_previous_trading_day(check_date)
        if prev_day:
            lines.append(f"上个交易日: {prev_day}")

        lines.append("=" * 60)

        return "\n".join(lines)

    def format_trading_days_range(
        self, start_date: Optional[str] = None, end_date: Optional[str] = None
    ) -> str:
        trading_days = self.get_trading_days(start_date, end_date)

        if not trading_days:
            return "未找到交易日数据"

        s_date = start_date if start_date else get_default_start_date(30)
        e_date = end_date if end_date else get_default_end_date()

        lines = []
        lines.append("=" * 80)
        lines.append(f"交易日历 ({s_date} 至 {e_date})")
        lines.append("=" * 80)
        lines.append(f"{'日期':<12} {'状态':<10}")
        lines.append("-" * 80)

        for day in trading_days:
            status = "交易日" if day["is_trading_day"] == "1" else "----"
            lines.append(f"{day['calendar_date']:<12} {status:<10}")

        lines.append("=" * 80)

        return "\n".join(lines)
