import sqlite3
import re
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any, Tuple
from .baostock_client import BaostockClient
from .utils import get_db_path, format_date


class CacheManager:
    REFRESH_INTERVAL_MONTHS = 1
    DAILY_REFRESH_ENABLED = True

    def __init__(self):
        self.db_path = get_db_path()
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _get_last_trading_day(
        self, client, check_date: Optional[str] = None
    ) -> Optional[str]:
        if check_date is None:
            check_date = format_date(datetime.now())

        try:
            dt = datetime.strptime(check_date, "%Y-%m-%d")
        except ValueError:
            return None

        for days_back in range(0, 30):
            current_dt = dt - timedelta(days=days_back)
            start_date = format_date(current_dt)
            end_date = start_date

            trade_dates = client.query_trade_dates(start_date, end_date)
            if trade_dates and len(trade_dates) > 0:
                if trade_dates[0]["is_trading_day"] == "1":
                    return trade_dates[0]["calendar_date"]

        return None

    def _init_db(self):
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS stock_basics (
                code TEXT PRIMARY KEY,
                name TEXT,
                market TEXT,
                type TEXT,
                industry TEXT,
                list_date TEXT,
                updated_at TEXT
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cache_meta (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TEXT
            )
        """)

        conn.commit()
        conn.close()

    def _get_meta_time(self, key: str) -> Optional[datetime]:
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM cache_meta WHERE key = ?", (key,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return None

        try:
            return datetime.fromisoformat(row[0])
        except (ValueError, TypeError):
            return None

    def _set_meta(
        self,
        cursor: sqlite3.Cursor,
        key: str,
        value: str,
        updated_at: Optional[str] = None,
    ):
        timestamp = updated_at or format_date(datetime.now())
        cursor.execute(
            """
            INSERT OR REPLACE INTO cache_meta (key, value, updated_at)
            VALUES (?, ?, ?)
        """,
            (key, value, timestamp),
        )

    def _get_last_refresh_time(self) -> Optional[datetime]:
        return self._get_meta_time("last_refresh")

    def _get_last_daily_delta_refresh_time(self) -> Optional[datetime]:
        return self._get_meta_time("last_daily_delta_refresh")

    def _is_first_refresh(self) -> bool:
        return self._get_last_refresh_time() is None

    def _is_over_month_since_last_refresh(self) -> bool:
        last_refresh = self._get_last_refresh_time()
        if last_refresh is None:
            return True
        now = datetime.now()
        return (now - last_refresh) > timedelta(days=self.REFRESH_INTERVAL_MONTHS * 30)

    def _is_today_already_delta_refreshed(self) -> bool:
        last_delta = self._get_last_daily_delta_refresh_time()
        if last_delta is None:
            return False
        now = datetime.now()
        return last_delta.date() == now.date()

    def should_full_refresh(self) -> bool:
        return self._is_first_refresh() or self._is_over_month_since_last_refresh()

    def _get_existing_codes(self) -> set:
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute("SELECT code FROM stock_basics")
        rows = cursor.fetchall()

        conn.close()

        return {row[0] for row in rows}

    def _get_all_cached_stocks(self) -> List[Tuple[str, str]]:
        conn = self._connect()
        cursor = conn.cursor()
        cursor.execute("SELECT code, name FROM stock_basics ORDER BY code")
        rows = cursor.fetchall()
        conn.close()
        return [(row[0], row[1] or "") for row in rows]

    def _update_stock_industry(
        self, cursor: sqlite3.Cursor, code: str, industry: str, updated_at: str
    ):
        cursor.execute(
            """
            UPDATE stock_basics
            SET industry = ?, updated_at = ?
            WHERE code = ?
        """,
            (industry, updated_at, code),
        )

    def _is_valid_cached_industry(self, code: str, industry: Optional[str]) -> bool:
        if not industry:
            return False
        if industry == code:
            return False
        if re.match(r"^(sh|sz|bj)\.\d+$", industry.lower()):
            return False
        return True

    def _prepare_stock_row(self, basic_stock: Dict[str, Any], updated_at: str) -> tuple:
        code = basic_stock["code"]
        market = code.split(".")[0] if "." in code else ""
        stock_type = "stock" if basic_stock.get("type") == "1" else "etf"
        return (
            code,
            basic_stock.get("code_name", ""),
            market,
            stock_type,
            "",
            basic_stock.get("ipoDate", ""),
            updated_at,
        )

    def _bulk_upsert_stock_basics_preserve_industry(
        self, cursor: sqlite3.Cursor, rows: List[tuple]
    ):
        if not rows:
            return

        cursor.executemany(
            """
            INSERT INTO stock_basics (code, name, market, type, industry, list_date, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(code) DO UPDATE SET
                name = excluded.name,
                market = excluded.market,
                type = excluded.type,
                list_date = excluded.list_date,
                updated_at = excluded.updated_at,
                industry = CASE
                    WHEN stock_basics.industry IS NOT NULL AND stock_basics.industry != ''
                    THEN stock_basics.industry
                    ELSE excluded.industry
                END
        """,
            rows,
        )

    def _get_effective_industry_date(
        self, client: BaostockClient, date: Optional[str] = None
    ) -> Optional[str]:
        if date:
            return date
        return self._get_last_trading_day(client)

    def _fetch_industry_from_baostock(
        self, client: BaostockClient, code: str, date: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        effective_date = self._get_effective_industry_date(client, date)
        if not effective_date:
            return None

        result = client.query_stock_industry(code, effective_date)
        if not result:
            return None

        result["updateDate"] = result.get("updateDate") or effective_date
        return result

    def get_or_cache_stock_industry(
        self,
        code: str,
        date: Optional[str] = None,
        client: Optional[BaostockClient] = None,
    ) -> Optional[Dict[str, Any]]:
        stock = self.get_stock_by_code(code)
        if stock and self._is_valid_cached_industry(code, stock.get("industry")):
            return {
                "code": code,
                "name": stock.get("name"),
                "industry": stock["industry"],
                "source": "cache",
            }

        if client is not None:
            result = self._fetch_industry_from_baostock(client, code, date)
            if not result:
                return None
        else:
            with BaostockClient() as managed_client:
                result = self._fetch_industry_from_baostock(managed_client, code, date)
                if not result:
                    return None

        industry = result.get("industry", "")
        if industry:
            conn = self._connect()
            cursor = conn.cursor()
            self._update_stock_industry(
                cursor,
                code,
                industry,
                format_date(datetime.now()),
            )
            conn.commit()
            conn.close()

        stock = self.get_stock_by_code(code)
        return {
            "code": result["code"],
            "name": stock.get("name") if stock else None,
            "industry": result.get("industry"),
            "classification": result.get("industryClassification"),
            "update_date": result.get("updateDate"),
            "source": "baostock",
        }

    def refresh_all_industries(self) -> int:
        print("⚠️  注意：全量刷新行业信息可能需要较长时间，请耐心等待...")
        print("正在刷新全量行业信息...")

        stocks = self._get_all_cached_stocks()
        if not stocks:
            print("未发现股票基础信息，先执行基础信息全量刷新...")
            self.refresh_stock_basics()
            stocks = self._get_all_cached_stocks()

        with BaostockClient() as client:
            effective_date = self._get_effective_industry_date(client)
            if not effective_date:
                print("警告: 无法获取有效的交易日")
                return 0

            conn = self._connect()
            cursor = conn.cursor()
            updated_at = format_date(datetime.now())
            updated_count = 0

            for index, (code, _) in enumerate(stocks, start=1):
                result = self._fetch_industry_from_baostock(
                    client, code, effective_date
                )
                if result and result.get("industry"):
                    self._update_stock_industry(
                        cursor,
                        code,
                        result["industry"],
                        updated_at,
                    )
                    updated_count += 1

                if index % 500 == 0:
                    print(f"已处理 {index}/{len(stocks)} 只股票...")

            conn.commit()
            conn.close()
            return updated_count

    def refresh_stock_basics(self) -> int:
        print("⚠️  注意：完整刷新股票数据可能需要较长时间（几分钟），请耐心等待...")
        print("正在刷新股票基本信息...")

        with BaostockClient() as client:
            print("正在获取所有股票基本信息...")
            all_basic_stocks = client.query_stock_basic()
            print(f"获取到 {len(all_basic_stocks)} 只股票基本信息")

            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("PRAGMA synchronous = NORMAL")

            now = format_date(datetime.now())
            rows = [self._prepare_stock_row(stock, now) for stock in all_basic_stocks]

            print("正在批量写入数据库...")
            self._bulk_upsert_stock_basics_preserve_industry(cursor, rows)
            success_count = len(rows)

            self._set_meta(cursor, "last_refresh", now, now)

            conn.commit()
            conn.close()

            return success_count

    def daily_delta_refresh(self) -> int:
        print("正在执行每日差异刷新...")

        with BaostockClient() as client:
            trading_day = self._get_last_trading_day(client)
            if not trading_day:
                print("警告: 无法获取有效的交易日")
                return 0

            print(f"使用交易日: {trading_day}")

            existing_codes = self._get_existing_codes()
            print(f"数据库中现有 {len(existing_codes)} 只股票")

            print("正在获取最新股票列表...")
            current_stocks = client.query_all_stock(date=trading_day)
            print(f"最新股票列表有 {len(current_stocks)} 只股票")

            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("PRAGMA synchronous = NORMAL")

            now = format_date(datetime.now())
            now_full = datetime.now().isoformat()
            added_count = 0
            new_rows = []

            for stock in current_stocks:
                code = stock["code"]
                if code not in existing_codes:
                    name = stock["code_name"]
                    try:
                        basic_info_list = client.query_stock_basic(code)
                        if basic_info_list and len(basic_info_list) > 0:
                            new_rows.append(
                                self._prepare_stock_row(basic_info_list[0], now)
                            )
                        else:
                            fallback_type = (
                                "etf"
                                if stock["code"].startswith(("sh.5", "sz.15"))
                                else "stock"
                            )
                            new_rows.append(
                                (
                                    code,
                                    stock["code_name"],
                                    code.split(".")[0] if "." in code else "",
                                    fallback_type,
                                    "",
                                    "",
                                    now,
                                )
                            )
                    except Exception:
                        new_rows.append(
                            (
                                code,
                                stock["code_name"],
                                code.split(".")[0] if "." in code else "",
                                "stock",
                                "",
                                "",
                                now,
                            )
                        )
                    added_count += 1
                    print(f"  新增股票: {code} - {name}")

            self._bulk_upsert_stock_basics_preserve_industry(cursor, new_rows)
            self._set_meta(cursor, "last_refresh", now, now)
            self._set_meta(cursor, "last_daily_delta_refresh", now_full, now)

            conn.commit()
            conn.close()

            return added_count

    def auto_refresh(self) -> bool:
        if self.should_full_refresh():
            print("📋 检测到需要完整刷新（首次使用或超过1个月未刷新）")
            count = self.refresh_stock_basics()
            print(f"✅ 已刷新 {count} 只股票信息")
            return True
        elif (
            self.DAILY_REFRESH_ENABLED and not self._is_today_already_delta_refreshed()
        ):
            print("📋 执行每日差异刷新")
            added = self.daily_delta_refresh()
            if added > 0:
                print(f"✅ 已新增 {added} 只股票信息")
            else:
                print("✅ 没有新增股票")
            return True
        elif self._is_today_already_delta_refreshed():
            print("✅ 今天已做过增量刷新，跳过")
            return False
        return False

    def search_stocks(
        self,
        name: Optional[str] = None,
        code: Optional[str] = None,
        market: Optional[str] = None,
        stock_type: Optional[str] = None,
        industry: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        conn = self._connect()
        cursor = conn.cursor()

        query = "SELECT code, name, market, type, industry, list_date FROM stock_basics WHERE 1=1"
        params = []

        if name:
            query += " AND name LIKE ?"
            params.append(f"%{name}%")

        if code:
            query += " AND code LIKE ?"
            params.append(f"%{code}%")

        if market:
            query += " AND market = ?"
            params.append(market)

        if stock_type:
            query += " AND type = ?"
            params.append(stock_type)

        if industry:
            query += " AND industry LIKE ?"
            params.append(f"%{industry}%")

        query += " ORDER BY code LIMIT 100"

        cursor.execute(query, params)
        rows = cursor.fetchall()

        conn.close()

        result = []
        for row in rows:
            result.append(
                {
                    "code": row[0],
                    "name": row[1],
                    "market": row[2],
                    "type": row[3],
                    "industry": row[4],
                    "list_date": row[5],
                }
            )

        return result

    def get_stock_by_code(self, code: str) -> Optional[Dict[str, Any]]:
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT code, name, market, type, industry, list_date FROM stock_basics WHERE code = ?",
            (code,),
        )
        row = cursor.fetchone()

        conn.close()

        if row:
            return {
                "code": row[0],
                "name": row[1],
                "market": row[2],
                "type": row[3],
                "industry": row[4],
                "list_date": row[5],
            }
        return None

    def ensure_stock_industry(
        self,
        code: str,
        date: Optional[str] = None,
        client: Optional[BaostockClient] = None,
    ) -> Optional[str]:
        result = self.get_or_cache_stock_industry(code, date, client=client)
        if not result:
            return None
        return result.get("industry")

    def get_stock_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        conn = self._connect()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT code, name, market, type, industry, list_date FROM stock_basics WHERE name = ?",
            (name,),
        )
        row = cursor.fetchone()

        conn.close()

        if row:
            return {
                "code": row[0],
                "name": row[1],
                "market": row[2],
                "type": row[3],
                "industry": row[4],
                "list_date": row[5],
            }
        return None
