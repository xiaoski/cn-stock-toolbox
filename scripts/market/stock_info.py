from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List

from core.baostock_client import BaostockClient
from core.cache_manager import CacheManager
from core.utils import get_market_display, get_type_display, parse_date, format_date


class StockInfo:
    def __init__(self):
        self.cache = CacheManager()

    def _is_code_like(self, keyword: str) -> bool:
        value = keyword.strip().lower()
        if "." in value:
            market, _, code = value.partition(".")
            return market in {"sh", "sz", "bj"} and code.isdigit()
        return value.isdigit()

    def _normalize_code(self, keyword: str) -> str:
        value = keyword.strip().lower()
        if "." in value:
            return value
        if value.startswith(("60", "68", "90", "51", "58", "56")):
            return f"sh.{value}"
        if value.startswith(("00", "30", "12", "15", "16", "18", "20")):
            return f"sz.{value}"
        if value.startswith(("4", "8")):
            return f"bj.{value}"
        return value

    def _search_cached_candidates(self, keyword: str) -> List[Dict[str, Any]]:
        conn = self.cache._connect()
        cursor = conn.cursor()
        like_keyword = f"%{keyword}%"
        cursor.execute(
            """
            SELECT code, name, market, type, industry, list_date, updated_at
            FROM stock_basics
            WHERE name = ? OR code = ? OR name LIKE ? OR code LIKE ?
            ORDER BY CASE WHEN name = ? THEN 0 WHEN code = ? THEN 1 ELSE 2 END, code
        """,
            (keyword, keyword, like_keyword, like_keyword, keyword, keyword),
        )
        rows = cursor.fetchall()
        conn.close()

        results = []
        for row in rows:
            results.append(
                {
                    "code": row[0],
                    "name": row[1],
                    "market": row[2],
                    "type": row[3],
                    "industry": row[4],
                    "list_date": row[5],
                    "updated_at": row[6],
                    "market_display": get_market_display(row[2]) if row[2] else "",
                    "type_display": get_type_display(row[3]) if row[3] else "",
                }
            )
        return results

    def _get_effective_trade_date(
        self, client: BaostockClient, reference_date: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        target_date = reference_date or format_date(datetime.now())
        target_dt = parse_date(target_date)
        if target_dt is None:
            return None

        current_day = client.query_trade_dates(target_date, target_date)
        if current_day and current_day[0]["is_trading_day"] == "1":
            return {"date": target_date, "is_previous": False}

        for days_back in range(1, 32):
            candidate = format_date(target_dt - timedelta(days=days_back))
            trading_days = client.query_trade_dates(candidate, candidate)
            if trading_days and trading_days[0]["is_trading_day"] == "1":
                return {"date": candidate, "is_previous": True}

        return None

    def _get_quote(
        self,
        client: BaostockClient,
        code: str,
        reference_date: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        effective_trade = self._get_effective_trade_date(client, reference_date)
        if not effective_trade:
            return None

        trade_date = effective_trade["date"]
        kline_data = client.query_history_k_data_plus(
            code=code,
            start_date=trade_date,
            end_date=trade_date,
            frequency="d",
        )
        if not kline_data:
            return None

        quote = kline_data[-1]
        quote["is_previous_trading_day"] = effective_trade["is_previous"]
        quote["effective_trade_date"] = trade_date
        return quote

    def name_to_code(self, name: str) -> Optional[Dict[str, Any]]:
        stock = self.cache.get_stock_by_name(name)
        if stock:
            return stock
        return None

    def code_to_name(self, code: str) -> Optional[Dict[str, Any]]:
        normalized_code = self._normalize_code(code)
        stock = self.cache.get_stock_by_code(normalized_code)
        if stock:
            return stock

        with BaostockClient() as client:
            info_list = client.query_stock_basic(normalized_code)
            if info_list:
                info = info_list[0]
                return {
                    "code": info["code"],
                    "name": info["code_name"],
                    "market": info["code"].split(".")[0] if "." in info["code"] else "",
                }
        return None

    def resolve_query(self, keyword: str) -> Dict[str, Any]:
        normalized = (
            self._normalize_code(keyword) if self._is_code_like(keyword) else keyword
        )

        if self._is_code_like(keyword):
            stock = self.code_to_name(normalized)
            if stock:
                return {"mode": "single", "stock": stock}
            return {"mode": "empty", "keyword": keyword}

        candidates = self._search_cached_candidates(keyword)
        exact_name_matches = [item for item in candidates if item["name"] == keyword]

        if len(exact_name_matches) == 1:
            return {"mode": "single", "stock": exact_name_matches[0]}
        if candidates:
            return {"mode": "candidates", "keyword": keyword, "candidates": candidates}
        return {"mode": "empty", "keyword": keyword}

    def get_stock_info(
        self, code: str, reference_date: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        normalized_code = self._normalize_code(code)
        stock = self.cache.get_stock_by_code(normalized_code)

        with BaostockClient() as client:
            basic_info_list = client.query_stock_basic(normalized_code)
            if not basic_info_list:
                return None

            basic_info = basic_info_list[0]
            cached_industry = self.cache.ensure_stock_industry(
                normalized_code, client=client
            )
            quote = self._get_quote(client, normalized_code, reference_date)

            result = {
                "code": basic_info["code"],
                "name": basic_info["code_name"],
                "market": basic_info["code"].split(".")[0]
                if "." in basic_info["code"]
                else "",
                "ipo_date": basic_info["ipoDate"],
                "out_date": basic_info["outDate"],
                "type": basic_info["type"],
                "status": basic_info["status"],
                "industry": cached_industry,
                "quote": quote,
            }

            if stock:
                result["market_display"] = get_market_display(stock.get("market", ""))
                result["type_display"] = get_type_display(stock.get("type", ""))
            else:
                result["market_display"] = get_market_display(result["market"])
                result["type_display"] = get_type_display(
                    "stock" if basic_info["type"] == "1" else "etf"
                )

            return result

    def format_candidates(self, keyword: str, candidates: List[Dict[str, Any]]) -> str:
        lines = []
        lines.append("=" * 100)
        lines.append(f"找到多个候选，请使用更完整的名称或股票代码: {keyword}")
        lines.append("=" * 100)
        lines.append(
            f"{'代码':<12} {'名称':<12} {'市场':<6} {'类型':<8} {'行业':<16} {'上市日期':<12}"
        )
        lines.append("-" * 100)
        for item in candidates:
            lines.append(
                f"{item['code']:<12} "
                f"{item['name']:<12} "
                f"{item.get('market_display', ''):<6} "
                f"{item.get('type_display', ''):<8} "
                f"{(item.get('industry') or ''):<16} "
                f"{(item.get('list_date') or ''):<12}"
            )
        lines.append("=" * 100)
        return "\n".join(lines)

    def format_stock_query(
        self, keyword: str, reference_date: Optional[str] = None
    ) -> str:
        result = self.resolve_query(keyword)
        if result["mode"] == "single":
            return self.format_stock_info(
                result["stock"]["code"], reference_date=reference_date
            )
        if result["mode"] == "candidates":
            return self.format_candidates(keyword, result["candidates"])
        return f"未找到与 {keyword} 对应的股票"

    def format_stock_info(self, code: str, reference_date: Optional[str] = None) -> str:
        info = self.get_stock_info(code, reference_date=reference_date)
        if not info:
            return f"未找到股票代码 {code} 的信息"

        lines = []
        lines.append("=" * 60)
        lines.append("股票基本信息")
        lines.append("=" * 60)
        lines.append(f"股票代码: {info['code']}")
        lines.append(f"股票名称: {info['name']}")
        if info.get("market_display"):
            lines.append(f"市场: {info['market_display']}")
        if info.get("type_display"):
            lines.append(f"类型: {info['type_display']}")
        lines.append(f"上市日期: {info['ipo_date']}")
        if info["out_date"]:
            lines.append(f"退市日期: {info['out_date']}")
        if info["industry"]:
            lines.append(f"所属行业: {info['industry']}")
        lines.append(f"状态: {'上市' if info['status'] == '1' else '退市'}")

        quote = info.get("quote")
        if quote:
            title = f"当前行情 ({quote['effective_trade_date']})"
            if quote.get("is_previous_trading_day"):
                title = f"当前行情 (上个交易日 {quote['effective_trade_date']})"
            pct_chg = float(quote.get("pctChg") or 0)
            pct_sign = "+" if pct_chg >= 0 else ""
            lines.append("-" * 60)
            lines.append(title)
            lines.append(f"最新价: {float(quote['close']):.2f}")
            lines.append(f"开盘: {float(quote['open']):.2f}")
            lines.append(f"最高: {float(quote['high']):.2f}")
            lines.append(f"最低: {float(quote['low']):.2f}")
            lines.append(f"昨收: {float(quote['preclose']):.2f}")
            lines.append(f"涨跌幅: {pct_sign}{pct_chg:.2f}%")
            lines.append(f"成交量: {int(float(quote['volume'])):,}")
            lines.append(f"成交额: {float(quote['amount']):,.2f}")

        lines.append("=" * 60)
        return "\n".join(lines)
