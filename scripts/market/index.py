from typing import Optional, Dict, Any, List
from core.baostock_client import BaostockClient
from core.utils import get_default_start_date, get_default_end_date


class IndexQuery:
    def __init__(self):
        pass

    def get_index_info(self, code: str) -> Optional[Dict[str, Any]]:
        with BaostockClient() as client:
            start_date = get_default_start_date(30)
            end_date = get_default_end_date()

            kline_data = client.query_history_k_data_plus(
                code, start_date, end_date, frequency="d"
            )

            if kline_data:
                latest = kline_data[-1]
                previous = kline_data[-2] if len(kline_data) >= 2 else None

                try:
                    close = float(latest["close"]) if latest["close"] else 0
                    preclose = float(latest["preclose"]) if latest["preclose"] else 0
                    volume = int(float(latest["volume"])) if latest["volume"] else 0
                    amount = float(latest["amount"]) if latest["amount"] else 0
                    pct_chg = float(latest["pctChg"]) if latest["pctChg"] else 0

                    return {
                        "code": code,
                        "date": latest["date"],
                        "close": close,
                        "preclose": preclose,
                        "volume": volume,
                        "amount": amount,
                        "pct_chg": pct_chg,
                        "high": float(latest["high"]) if latest["high"] else 0,
                        "low": float(latest["low"]) if latest["low"] else 0,
                    }
                except (ValueError, TypeError):
                    pass

        return None

    def get_all_indexes(self) -> List[Dict[str, Any]]:
        with BaostockClient() as client:
            return client.query_index_all()

    def format_index_info(self, code: str) -> str:
        info = self.get_index_info(code)
        if not info:
            return f"未找到指数代码 {code} 的信息"

        pct_sign = "+" if info["pct_chg"] >= 0 else ""

        lines = []
        lines.append("=" * 60)
        lines.append(f"指数行情 - {code}")
        lines.append("=" * 60)
        lines.append(f"日期: {info['date']}")
        lines.append(f"收盘: {info['close']:,.2f}")
        lines.append(f"昨收: {info['preclose']:,.2f}")
        lines.append(f"最高: {info['high']:,.2f}")
        lines.append(f"最低: {info['low']:,.2f}")
        lines.append(f"成交量: {info['volume']:,}")
        lines.append(f"成交额: {info['amount']:,.2f}")
        lines.append(f"涨跌幅: {pct_sign}{info['pct_chg']:.2f}%")
        lines.append("=" * 60)

        return "\n".join(lines)
