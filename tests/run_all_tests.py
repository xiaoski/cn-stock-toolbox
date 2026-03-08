import sys
import os

print("=" * 60)
print("Running all tests for cn-stock-toolbox")
print("=" * 60)
print()

print("📋 Test 1: utils module")
print("-" * 60)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from test_utils import (
    test_format_date,
    test_parse_date,
    test_get_default_start_date,
    test_get_default_end_date,
    test_get_market_display,
    test_get_type_display,
)

test_format_date()
print("✓ test_format_date passed")

test_parse_date()
print("✓ test_parse_date passed")

test_get_default_start_date()
print("✓ test_get_default_start_date passed")

test_get_default_end_date()
print("✓ test_get_default_end_date passed")

test_get_market_display()
print("✓ test_get_market_display passed")

test_get_type_display()
print("✓ test_get_type_display passed")

print()
print("✅ All utils module tests passed!")
print()

print("📋 Test 2: database module")
print("-" * 60)
from test_database import (
    test_init_db,
    test_add_holding,
    test_remove_holding,
    test_get_holding,
    test_update_holding_name,
)

test_init_db()
print("✓ test_init_db passed")

test_add_holding()
print("✓ test_add_holding passed")

test_remove_holding()
print("✓ test_remove_holding passed")

test_get_holding()
print("✓ test_get_holding passed")

test_update_holding_name()
print("✓ test_update_holding_name passed")

print()
print("✅ All database module tests passed!")
print()

print("📋 Test 3: cache manager module")
print("-" * 60)
from test_cache_manager import (
    test_refresh_stock_basics_uses_bulk_basic_query_only,
    test_get_or_cache_stock_industry_updates_database,
    test_refresh_all_industries_updates_all_cached_stocks,
)

test_refresh_stock_basics_uses_bulk_basic_query_only()
print("✓ test_refresh_stock_basics_uses_bulk_basic_query_only passed")

test_get_or_cache_stock_industry_updates_database()
print("✓ test_get_or_cache_stock_industry_updates_database passed")

test_refresh_all_industries_updates_all_cached_stocks()
print("✓ test_refresh_all_industries_updates_all_cached_stocks passed")

print()
print("✅ All cache manager module tests passed!")
print()

print("📋 Test 4: stock info module")
print("-" * 60)
from test_stock_info import (
    test_query_stock_candidates_for_partial_name,
    test_format_stock_info_includes_previous_trading_day_quote,
    test_get_stock_info_uses_single_baostock_session_for_quote_and_industry,
)
from test_baostock_client import test_query_stock_industry_maps_fields_correctly

test_query_stock_candidates_for_partial_name()
print("✓ test_query_stock_candidates_for_partial_name passed")

test_format_stock_info_includes_previous_trading_day_quote()
print("✓ test_format_stock_info_includes_previous_trading_day_quote passed")

test_get_stock_info_uses_single_baostock_session_for_quote_and_industry()
print("✓ test_get_stock_info_uses_single_baostock_session_for_quote_and_industry passed")

test_query_stock_industry_maps_fields_correctly()
print("✓ test_query_stock_industry_maps_fields_correctly passed")

print()
print("✅ All stock info module tests passed!")
print()

print("=" * 60)
print("🎉 All tests passed!")
print("=" * 60)
