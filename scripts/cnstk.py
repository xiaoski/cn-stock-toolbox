#!/usr/bin/env python3
import sys
import os
import argparse
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.cache_manager import CacheManager
from core.baostock_client import BaostockClient
from core.utils import format_date
from portfolio.database import PortfolioDatabase
from portfolio.calculator import ProfitCalculator
from market.stock_info import StockInfo
from market.kline import KlineQuery
from market.index import IndexQuery
from market.trading_day import TradingDayQuery
from market.industry import IndustryQuery
from market.search import StockSearch


def auto_refresh():
    cache = CacheManager()
    cache.auto_refresh()


def cmd_refresh(args):
    print("正在刷新股票基本信息...")
    cache = CacheManager()
    count = cache.refresh_stock_basics()
    print(f"已刷新 {count} 只股票信息")


def cmd_refresh_industries(args):
    cache = CacheManager()
    count = cache.refresh_all_industries()
    print(f"已刷新 {count} 只股票的行业信息")


def cmd_search(args):
    search = StockSearch()
    print(
        search.format_search_results(
            name=args.name,
            code=args.code,
            market=args.market,
            stock_type=args.type,
            industry=args.industry,
        )
    )


def cmd_portfolio_add(args):
    db = PortfolioDatabase()

    stock_info = StockInfo()
    stock = stock_info.code_to_name(args.code)
    stock_name = stock.get("name") if stock else None

    holding_id = db.add_holding(
        stock_code=args.code,
        stock_name=stock_name,
        quantity=args.quantity,
        buy_price=args.price,
        buy_date=args.date,
    )
    print(f"✅ 持仓已添加 (ID: {holding_id})")


def cmd_portfolio_remove(args):
    db = PortfolioDatabase()
    if db.remove_holding(args.id):
        print(f"✅ 持仓已删除 (ID: {args.id})")
    else:
        print(f"❌ 未找到持仓 ID: {args.id}")


def cmd_portfolio_list(args):
    db = PortfolioDatabase()
    holdings = db.get_holdings()

    if not holdings:
        print("暂无持仓")
        return

    print("=" * 100)
    print("持仓列表")
    print("=" * 100)
    print(
        f"{'ID':<6} {'代码':<12} {'名称':<12} {'数量':>8} {'买入价':>10} {'买入日期':<12}"
    )
    print("-" * 100)

    for holding in holdings:
        print(
            f"{holding['id']:<6} "
            f"{holding['stock_code']:<12} "
            f"{(holding['stock_name'] or ''):<12} "
            f"{holding['quantity']:>8} "
            f"{holding['buy_price']:>10.2f} "
            f"{holding['buy_date']:<12}"
        )

    print("=" * 100)


def cmd_portfolio_profit(args):
    calculator = ProfitCalculator()
    print(calculator.format_profit_report())


def cmd_stock_name_to_code(args):
    stock_info = StockInfo()
    result = stock_info.name_to_code(args.name)

    if result:
        print(f"股票名称: {result.get('name', args.name)}")
        print(f"股票代码: {result.get('code')}")
    else:
        print(f"未找到股票名称: {args.name}")


def cmd_stock_code_to_name(args):
    stock_info = StockInfo()
    result = stock_info.code_to_name(args.code)

    if result:
        print(f"股票代码: {result.get('code', args.code)}")
        print(f"股票名称: {result.get('name')}")
    else:
        print(f"未找到股票代码: {args.code}")


def cmd_stock_info(args):
    stock_info = StockInfo()
    print(stock_info.format_stock_query(args.keyword))


def cmd_stock_query(args):
    stock_info = StockInfo()
    print(stock_info.format_stock_query(args.keyword))


def cmd_kline(args):
    kline = KlineQuery()
    print(
        kline.format_kline(
            code=args.code,
            start_date=args.start,
            end_date=args.end,
            frequency=args.freq,
        )
    )


def cmd_index(args):
    index = IndexQuery()
    print(index.format_index_info(args.code))


def cmd_trading_day(args):
    td = TradingDayQuery()

    if args.start and args.end:
        print(td.format_trading_days_range(args.start, args.end))
    else:
        print(td.format_trading_day(args.date))


def cmd_industry(args):
    industry = IndustryQuery()
    print(industry.format_industry(args.code))


def main():
    parser = argparse.ArgumentParser(
        description="cn-stock-toolbox - A-share query and portfolio management tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
常用指数代码:
  sh.000001  上证指数
  sz.399001  深证成指
  sz.399006  创业板指
        """,
    )

    subparsers = parser.add_subparsers(title="子命令", dest="command")

    # Refresh
    parser_refresh = subparsers.add_parser("refresh", help="全量刷新股票基本信息")
    parser_refresh.set_defaults(func=cmd_refresh)

    parser_refresh_industries = subparsers.add_parser(
        "refresh-industries", help="全量刷新股票行业信息"
    )
    parser_refresh_industries.set_defaults(func=cmd_refresh_industries)

    # Search
    parser_search = subparsers.add_parser("search", help="搜索股票")
    parser_search.add_argument("--name", help="按名称搜索")
    parser_search.add_argument("--code", help="按代码搜索")
    parser_search.add_argument("--market", help="按市场搜索 (sh/sz/bj)")
    parser_search.add_argument("--type", help="按类型搜索 (stock/etf)")
    parser_search.add_argument("--industry", help="按行业搜索")
    parser_search.set_defaults(func=cmd_search)

    # Portfolio
    parser_portfolio = subparsers.add_parser("portfolio", help="持仓管理")
    portfolio_subparsers = parser_portfolio.add_subparsers(
        title="持仓子命令", dest="portfolio_cmd"
    )

    # Portfolio add
    parser_pf_add = portfolio_subparsers.add_parser("add", help="添加持仓")
    parser_pf_add.add_argument("code", help="股票代码")
    parser_pf_add.add_argument("quantity", type=int, help="数量")
    parser_pf_add.add_argument("price", type=float, help="买入价格")
    parser_pf_add.add_argument("date", nargs="?", help="买入日期 (默认今天)")
    parser_pf_add.set_defaults(func=cmd_portfolio_add)

    # Portfolio remove
    parser_pf_remove = portfolio_subparsers.add_parser("remove", help="删除持仓")
    parser_pf_remove.add_argument("id", type=int, help="持仓ID")
    parser_pf_remove.set_defaults(func=cmd_portfolio_remove)

    # Portfolio list
    parser_pf_list = portfolio_subparsers.add_parser("list", help="查看持仓列表")
    parser_pf_list.set_defaults(func=cmd_portfolio_list)

    # Portfolio profit
    parser_pf_profit = portfolio_subparsers.add_parser("profit", help="查看持仓盈亏")
    parser_pf_profit.set_defaults(func=cmd_portfolio_profit)

    # Stock
    parser_stock = subparsers.add_parser("stock", help="股票查询")
    stock_subparsers = parser_stock.add_subparsers(title="股票子命令", dest="stock_cmd")

    # Stock name-to-code
    parser_s_n2c = stock_subparsers.add_parser("name-to-code", help="股票名称查代码")
    parser_s_n2c.add_argument("name", help="股票名称")
    parser_s_n2c.set_defaults(func=cmd_stock_name_to_code)

    # Stock code-to-name
    parser_s_c2n = stock_subparsers.add_parser("code-to-name", help="股票代码查名称")
    parser_s_c2n.add_argument("code", help="股票代码")
    parser_s_c2n.set_defaults(func=cmd_stock_code_to_name)

    # Stock info
    parser_s_info = stock_subparsers.add_parser(
        "info", help="按代码或名称查询股票基本信息"
    )
    parser_s_info.add_argument("keyword", help="股票代码或名称")
    parser_s_info.set_defaults(func=cmd_stock_info)

    # Stock query
    parser_s_query = stock_subparsers.add_parser(
        "query", help="自动识别代码或名称查询股票"
    )
    parser_s_query.add_argument("keyword", help="股票代码或名称")
    parser_s_query.set_defaults(func=cmd_stock_query)

    # Kline
    parser_kline = subparsers.add_parser("kline", help="查询K线")
    parser_kline.add_argument("code", help="股票代码")
    parser_kline.add_argument("--start", help="开始日期 (默认最近60天)")
    parser_kline.add_argument("--end", help="结束日期 (默认今天)")
    parser_kline.add_argument("--freq", default="d", help="频率 (d=日K, w=周K, m=月K)")
    parser_kline.set_defaults(func=cmd_kline)

    # Index
    parser_index = subparsers.add_parser("index", help="查询指数")
    parser_index.add_argument("code", help="指数代码")
    parser_index.set_defaults(func=cmd_index)

    # Trading day
    parser_td = subparsers.add_parser("trading-day", help="查询交易日")
    parser_td.add_argument("--date", help="查询指定日期")
    parser_td.add_argument("--start", help="开始日期")
    parser_td.add_argument("--end", help="结束日期")
    parser_td.set_defaults(func=cmd_trading_day)

    # Industry
    parser_industry = subparsers.add_parser("industry", help="查询股票行业")
    parser_industry.add_argument("code", help="股票代码")
    parser_industry.set_defaults(func=cmd_industry)

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return

    if args.command not in ["refresh", "refresh-industries"]:
        auto_refresh()

    with BaostockClient():
        args.func(args)


if __name__ == "__main__":
    main()
