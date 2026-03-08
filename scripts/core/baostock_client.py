import baostock as bs
from typing import Optional, Dict, Any, List


class BaostockClient:
    _global_logged_in = False
    _session_ref_count = 0

    def __init__(self):
        self.logged_in = False

    def login(self) -> bool:
        if not BaostockClient._global_logged_in:
            lg = bs.login()
            if lg.error_code != "0":
                print(f"baostock登录失败: {lg.error_msg}")
                return False
            BaostockClient._global_logged_in = True

        BaostockClient._session_ref_count += 1
        self.logged_in = True
        return True

    def logout(self) -> None:
        if self.logged_in:
            BaostockClient._session_ref_count = max(
                0, BaostockClient._session_ref_count - 1
            )
            if (
                BaostockClient._global_logged_in
                and BaostockClient._session_ref_count == 0
            ):
                bs.logout()
                BaostockClient._global_logged_in = False
            self.logged_in = False

    def __enter__(self) -> "BaostockClient":
        self.login()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.logout()

    def query_all_stock(self, date: Optional[str] = None) -> List[Dict[str, Any]]:
        rs = bs.query_all_stock(day=date if date else "")
        result_list = []
        while (rs.error_code == "0") & rs.next():
            row = rs.get_row_data()
            if len(row) >= 3:
                result_list.append(
                    {
                        "code": row[0] if len(row) > 0 else "",
                        "tradeStatus": row[1] if len(row) > 1 else "",
                        "code_name": row[2] if len(row) > 2 else "",
                    }
                )
        if rs.error_code != "0":
            print(f"查询股票列表失败: {rs.error_msg}")
        return result_list

    def query_stock_basic(self, code: Optional[str] = None) -> List[Dict[str, Any]]:
        rs = bs.query_stock_basic(code=code if code else "")
        result_list = []
        if rs.error_code != "0":
            print(f"查询股票基本信息失败: {rs.error_msg}")
            return result_list
        while (rs.error_code == "0") & rs.next():
            row = rs.get_row_data()
            if len(row) >= 6:
                result_list.append(
                    {
                        "code": row[0],
                        "code_name": row[1],
                        "ipoDate": row[2],
                        "outDate": row[3],
                        "type": row[4],
                        "status": row[5],
                    }
                )
        return result_list

    def query_history_k_data_plus(
        self,
        code: str,
        start_date: str,
        end_date: str,
        frequency: str = "d",
        adjustflag: str = "3",
    ) -> List[Dict[str, Any]]:
        fields = "date,code,open,high,low,close,preclose,volume,amount,adjustflag,turn,tradestatus,pctChg,isST"
        rs = bs.query_history_k_data_plus(
            code,
            fields,
            start_date=start_date,
            end_date=end_date,
            frequency=frequency,
            adjustflag=adjustflag,
        )
        result_list = []
        while (rs.error_code == "0") & rs.next():
            row = rs.get_row_data()
            result_list.append(
                {
                    "date": row[0],
                    "code": row[1],
                    "open": row[2],
                    "high": row[3],
                    "low": row[4],
                    "close": row[5],
                    "preclose": row[6],
                    "volume": row[7],
                    "amount": row[8],
                    "adjustflag": row[9],
                    "turn": row[10],
                    "tradestatus": row[11],
                    "pctChg": row[12],
                    "isST": row[13],
                }
            )
        if rs.error_code != "0":
            print(f"查询K线数据失败: {rs.error_msg}")
        return result_list

    def query_trade_dates(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        rs = bs.query_trade_dates(start_date=start_date, end_date=end_date)
        result_list = []
        while (rs.error_code == "0") & rs.next():
            row = rs.get_row_data()
            result_list.append({"calendar_date": row[0], "is_trading_day": row[1]})
        if rs.error_code != "0":
            print(f"查询交易日历失败: {rs.error_msg}")
        return result_list

    def query_index_all(self, date: Optional[str] = None) -> List[Dict[str, Any]]:
        rs = bs.query_index_all()
        result_list = []
        while (rs.error_code == "0") & rs.next():
            row = rs.get_row_data()
            result_list.append(
                {
                    "index_code": row[0],
                    "index_name": row[1],
                    "exchange": row[2],
                    "publisher": row[3],
                    "index_type": row[4],
                    "category": row[5],
                    "base_date": row[6],
                    "base_point": row[7],
                    "list_date": row[8],
                    "weight_type": row[9],
                    "index_source": row[10],
                    "is_new": row[11],
                }
            )
        if rs.error_code != "0":
            print(f"查询指数列表失败: {rs.error_msg}")
        return result_list

    def query_stock_industry(
        self, code: str, date: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        rs = bs.query_stock_industry(code=code, date=date if date else "")
        if rs.error_code != "0":
            print(f"查询股票行业失败: {rs.error_msg}")
            return None
        if rs.next():
            row = rs.get_row_data()
            if len(row) < 5:
                return None
            return {
                "updateDate": row[0],
                "code": row[1],
                "code_name": row[2],
                "industry": row[3],
                "industryClassification": row[4],
            }
        return None
