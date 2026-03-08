from typing import List, Dict, Any, Optional
from core.baostock_client import BaostockClient
from core.utils import get_default_start_date, get_default_end_date


class KlineQuery:
    def __init__(self):
        pass

    def get_kline(
        self,
        code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        frequency: str = "d",
        adjustflag: str = "3",
    ) -> List[Dict[str, Any]]:
        if start_date is None:
            start_date = get_default_start_date(60)
        if end_date is None:
            end_date = get_default_end_date()

        with BaostockClient() as client:
            return client.query_history_k_data_plus(
                code, start_date, end_date, frequency, adjustflag
            )

    def format_kline(
        self,
        code: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        frequency: str = "d",
    ) -> str:
        kline_data = self.get_kline(code, start_date, end_date, frequency)

        if not kline_data:
            return f"未找到股票代码 {code} 的K线数据"

        freq_display = {"d": "日K", "w": "周K", "m": "月K"}

        lines = []
        lines.append("=" * 100)
        lines.append(f"{code} {freq_display.get(frequency, frequency)}K线")
        lines.append("=" * 100)
        lines.append(
            f"{'日期':<12} {'开盘':>10} {'最高':>10} {'最低':>10} {'收盘':>10} {'成交量':>12} {'成交额':>14} {'涨跌幅':>10}"
        )
        lines.append("-" * 100)

        for data in kline_data:
            try:
                open_price = float(data["open"]) if data["open"] else 0
                high = float(data["high"]) if data["high"] else 0
                low = float(data["low"]) if data["low"] else 0
                close = float(data["close"]) if data["close"] else 0
                volume = int(float(data["volume"])) if data["volume"] else 0
                amount = float(data["amount"]) if data["amount"] else 0
                pct_chg = float(data["pctChg"]) if data["pctChg"] else 0

                pct_sign = "+" if pct_chg >= 0 else ""

                lines.append(
                    f"{data['date']:<12} "
                    f"{open_price:>10.2f} "
                    f"{high:>10.2f} "
                    f"{low:>10.2f} "
                    f"{close:>10.2f} "
                    f"{volume:>12,} "
                    f"{amount:>14,.2f} "
                    f"{pct_sign}{pct_chg:>9.2f}%"
                )
            except (ValueError, TypeError):
                continue

        lines.append("=" * 100)

        return "\n".join(lines)
