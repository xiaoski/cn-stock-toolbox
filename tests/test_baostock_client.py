import os
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from core.baostock_client import BaostockClient


class FakeResultSet:
    def __init__(self, fields, rows, error_code="0", error_msg="success"):
        self.fields = fields
        self.rows = rows
        self.error_code = error_code
        self.error_msg = error_msg
        self.index = -1

    def next(self):
        self.index += 1
        return self.index < len(self.rows)

    def get_row_data(self):
        return self.rows[self.index]


def test_query_stock_industry_maps_fields_correctly():
    rs = FakeResultSet(
        ["updateDate", "code", "code_name", "industry", "industryClassification"],
        [
            [
                "2026-03-02",
                "sh.601899",
                "紫金矿业",
                "B09有色金属矿采选业",
                "证监会行业分类",
            ]
        ],
    )

    with patch("core.baostock_client.bs.query_stock_industry", return_value=rs):
        client = BaostockClient()
        result = client.query_stock_industry("sh.601899", "2026-03-06")

    assert result == {
        "updateDate": "2026-03-02",
        "code": "sh.601899",
        "code_name": "紫金矿业",
        "industry": "B09有色金属矿采选业",
        "industryClassification": "证监会行业分类",
    }


def test_nested_clients_share_single_login_session():
    class LoginResult:
        error_code = "0"
        error_msg = "success"

    BaostockClient._session_ref_count = 0
    BaostockClient._global_logged_in = False

    with (
        patch(
            "core.baostock_client.bs.login", return_value=LoginResult()
        ) as mock_login,
        patch("core.baostock_client.bs.logout") as mock_logout,
    ):
        with BaostockClient() as outer_client:
            with BaostockClient() as inner_client:
                assert outer_client is not inner_client
                assert BaostockClient._global_logged_in is True
                assert BaostockClient._session_ref_count == 2

            assert BaostockClient._global_logged_in is True
            assert BaostockClient._session_ref_count == 1

        assert BaostockClient._global_logged_in is False
        assert BaostockClient._session_ref_count == 0

    assert mock_login.call_count == 1
    assert mock_logout.call_count == 1


if __name__ == "__main__":
    test_query_stock_industry_maps_fields_correctly()
    print("✓ test_query_stock_industry_maps_fields_correctly passed")
    test_nested_clients_share_single_login_session()
    print("✓ test_nested_clients_share_single_login_session passed")
