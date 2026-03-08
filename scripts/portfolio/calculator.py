from typing import List, Dict, Any, Optional
from datetime import datetime
from .database import PortfolioDatabase
from core.baostock_client import BaostockClient
from core.utils import format_date, get_default_start_date, get_default_end_date


class ProfitCalculator:
    def __init__(self):
        self.db = PortfolioDatabase()

    def get_current_price(self, stock_code: str) -> Optional[float]:
        with BaostockClient() as client:
            end_date = get_default_end_date()
            start_date = get_default_start_date(30)

            kline_data = client.query_history_k_data_plus(
                stock_code, start_date, end_date, frequency="d"
            )

            if kline_data:
                for data in reversed(kline_data):
                    if data.get("close") and data["close"] != "":
                        try:
                            return float(data["close"])
                        except (ValueError, TypeError):
                            continue

        return None

    def calculate_profit(self, holding: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        current_price = self.get_current_price(holding["stock_code"])

        if current_price is None:
            return None

        quantity = holding["quantity"]
        buy_price = holding["buy_price"]

        cost_value = quantity * buy_price
        current_value = quantity * current_price
        profit = current_value - cost_value
        profit_percent = (profit / cost_value * 100) if cost_value > 0 else 0

        return {
            "holding": holding,
            "current_price": current_price,
            "cost_value": cost_value,
            "current_value": current_value,
            "profit": profit,
            "profit_percent": profit_percent,
        }

    def get_portfolio_profit(self) -> Dict[str, Any]:
        holdings = self.db.get_holdings()

        results = []
        total_cost = 0.0
        total_current = 0.0

        for holding in holdings:
            profit_data = self.calculate_profit(holding)
            if profit_data:
                results.append(profit_data)
                total_cost += profit_data["cost_value"]
                total_current += profit_data["current_value"]

        total_profit = total_current - total_cost
        total_profit_percent = (
            (total_profit / total_cost * 100) if total_cost > 0 else 0
        )

        return {
            "holdings": results,
            "total_cost": total_cost,
            "total_current": total_current,
            "total_profit": total_profit,
            "total_profit_percent": total_profit_percent,
        }

    def format_profit_report(self) -> str:
        profit_data = self.get_portfolio_profit()

        lines = []
        lines.append("=" * 80)
        lines.append("持仓盈亏报告")
        lines.append("=" * 80)

        if not profit_data["holdings"]:
            lines.append("暂无持仓")
        else:
            lines.append(
                f"{'ID':<6} {'代码':<12} {'名称':<12} {'数量':>8} {'买入价':>10} {'现价':>10} {'市值':>12} {'盈亏':>12} {'盈亏%':>8}"
            )
            lines.append("-" * 80)

            for item in profit_data["holdings"]:
                holding = item["holding"]
                profit_sign = "+" if item["profit"] >= 0 else ""
                lines.append(
                    f"{holding['id']:<6} "
                    f"{holding['stock_code']:<12} "
                    f"{(holding['stock_name'] or ''):<12} "
                    f"{holding['quantity']:>8} "
                    f"{holding['buy_price']:>10.2f} "
                    f"{item['current_price']:>10.2f} "
                    f"{item['current_value']:>12.2f} "
                    f"{profit_sign}{item['profit']:>12.2f} "
                    f"{profit_sign}{item['profit_percent']:>7.2f}%"
                )

        lines.append("=" * 80)
        total_sign = "+" if profit_data["total_profit"] >= 0 else ""
        lines.append(
            f"{'合计':<30} "
            f"{'':>8} "
            f"{'':>10} "
            f"{'':>10} "
            f"{profit_data['total_current']:>12.2f} "
            f"{total_sign}{profit_data['total_profit']:>12.2f} "
            f"{total_sign}{profit_data['total_profit_percent']:>7.2f}%"
        )
        lines.append("=" * 80)

        return "\n".join(lines)
