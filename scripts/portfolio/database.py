import sqlite3
from typing import Optional, List, Dict, Any
from datetime import datetime
from core.utils import get_db_path, format_date


class PortfolioDatabase:
    def __init__(self):
        self.db_path = get_db_path()
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS holdings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                stock_code TEXT NOT NULL,
                stock_name TEXT,
                quantity INTEGER NOT NULL,
                buy_price REAL NOT NULL,
                buy_date TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.commit()
        conn.close()

    def add_holding(
        self,
        stock_code: str,
        stock_name: Optional[str],
        quantity: int,
        buy_price: float,
        buy_date: Optional[str] = None,
    ) -> int:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        if buy_date is None:
            buy_date = format_date(datetime.now())

        created_at = format_date(datetime.now())

        cursor.execute(
            """
            INSERT INTO holdings (stock_code, stock_name, quantity, buy_price, buy_date, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """,
            (stock_code, stock_name, quantity, buy_price, buy_date, created_at),
        )

        holding_id = cursor.lastrowid
        conn.commit()
        conn.close()

        if holding_id is None:
            raise ValueError("Failed to get last inserted ID")
        return holding_id

    def remove_holding(self, holding_id: int) -> bool:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("DELETE FROM holdings WHERE id = ?", (holding_id,))
        deleted = cursor.rowcount > 0

        conn.commit()
        conn.close()

        return deleted

    def get_holdings(self) -> List[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, stock_code, stock_name, quantity, buy_price, buy_date, created_at
            FROM holdings
            ORDER BY created_at DESC
        """)
        rows = cursor.fetchall()

        conn.close()

        result = []
        for row in rows:
            result.append(
                {
                    "id": row[0],
                    "stock_code": row[1],
                    "stock_name": row[2],
                    "quantity": row[3],
                    "buy_price": row[4],
                    "buy_date": row[5],
                    "created_at": row[6],
                }
            )

        return result

    def get_holding(self, holding_id: int) -> Optional[Dict[str, Any]]:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT id, stock_code, stock_name, quantity, buy_price, buy_date, created_at
            FROM holdings
            WHERE id = ?
        """,
            (holding_id,),
        )
        row = cursor.fetchone()

        conn.close()

        if row:
            return {
                "id": row[0],
                "stock_code": row[1],
                "stock_name": row[2],
                "quantity": row[3],
                "buy_price": row[4],
                "buy_date": row[5],
                "created_at": row[6],
            }
        return None

    def update_holding_name(self, holding_id: int, stock_name: str) -> bool:
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute(
            "UPDATE holdings SET stock_name = ? WHERE id = ?", (stock_name, holding_id)
        )
        updated = cursor.rowcount > 0

        conn.commit()
        conn.close()

        return updated
