from typing import Optional, List, Dict, Any
from core.cache_manager import CacheManager
from core.utils import get_market_display, get_type_display


class StockSearch:
    def __init__(self):
        self.cache = CacheManager()

    def search(
        self,
        name: Optional[str] = None,
        code: Optional[str] = None,
        market: Optional[str] = None,
        stock_type: Optional[str] = None,
        industry: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        results = self.cache.search_stocks(
            name=name,
            code=code,
            market=market,
            stock_type=stock_type,
            industry=industry,
        )

        for result in results:
            if result.get("market"):
                result["market_display"] = get_market_display(result["market"])
            if result.get("type"):
                result["type_display"] = get_type_display(result["type"])

        return results

    def format_search_results(
        self,
        name: Optional[str] = None,
        code: Optional[str] = None,
        market: Optional[str] = None,
        stock_type: Optional[str] = None,
        industry: Optional[str] = None,
    ) -> str:
        results = self.search(name, code, market, stock_type, industry)

        if not results:
            return "未找到符合条件的股票"

        conditions = []
        if name:
            conditions.append(f"名称包含: {name}")
        if code:
            conditions.append(f"代码包含: {code}")
        if market:
            conditions.append(f"市场: {market}")
        if stock_type:
            conditions.append(f"类型: {stock_type}")
        if industry:
            conditions.append(f"行业包含: {industry}")

        lines = []
        lines.append("=" * 100)
        lines.append("股票搜索结果")
        if conditions:
            lines.append(f"搜索条件: {' | '.join(conditions)}")
        lines.append(f"共找到 {len(results)} 只股票 (最多显示100只)")
        lines.append("=" * 100)
        lines.append(
            f"{'代码':<12} {'名称':<12} {'市场':<6} {'类型':<6} {'行业':<20} {'上市日期':<12}"
        )
        lines.append("-" * 100)

        for result in results:
            lines.append(
                f"{result['code']:<12} "
                f"{result['name']:<12} "
                f"{result.get('market_display', result.get('market', '')):<6} "
                f"{result.get('type_display', result.get('type', '')):<6} "
                f"{(result.get('industry', '') or ''):<20} "
                f"{(result.get('list_date', '') or ''):<12}"
            )

        lines.append("=" * 100)

        return "\n".join(lines)
