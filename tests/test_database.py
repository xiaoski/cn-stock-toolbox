import sys
import os
import tempfile
import shutil
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))

from portfolio.database import PortfolioDatabase


def test_init_db():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    try:
        os.environ["DATA_DIR"] = temp_dir

        db = PortfolioDatabase()
        assert db is not None

        holdings = db.get_holdings()
        assert isinstance(holdings, list)
        assert len(holdings) == 0
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_add_holding():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    try:
        os.environ["DATA_DIR"] = temp_dir

        db = PortfolioDatabase()
        holding_id = db.add_holding("sh.600000", "浦发银行", 100, 10.5, "2024-01-01")
        assert holding_id > 0

        holdings = db.get_holdings()
        assert len(holdings) == 1
        assert holdings[0]["stock_code"] == "sh.600000"
        assert holdings[0]["stock_name"] == "浦发银行"
        assert holdings[0]["quantity"] == 100
        assert holdings[0]["buy_price"] == 10.5
        assert holdings[0]["buy_date"] == "2024-01-01"
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_remove_holding():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    try:
        os.environ["DATA_DIR"] = temp_dir

        db = PortfolioDatabase()
        holding_id = db.add_holding("sh.600000", "浦发银行", 100, 10.5, "2024-01-01")

        result = db.remove_holding(holding_id)
        assert result is True

        holdings = db.get_holdings()
        assert len(holdings) == 0
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_get_holding():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    try:
        os.environ["DATA_DIR"] = temp_dir

        db = PortfolioDatabase()
        holding_id = db.add_holding("sh.600000", "浦发银行", 100, 10.5, "2024-01-01")

        holding = db.get_holding(holding_id)
        assert holding is not None
        assert holding["id"] == holding_id
        assert holding["stock_code"] == "sh.600000"

        assert db.get_holding(9999) is None
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


def test_update_holding_name():
    temp_dir = tempfile.mkdtemp()
    original_data_dir = os.environ.get("DATA_DIR")
    try:
        os.environ["DATA_DIR"] = temp_dir

        db = PortfolioDatabase()
        holding_id = db.add_holding("sh.600000", "浦发银行", 100, 10.5, "2024-01-01")

        result = db.update_holding_name(holding_id, "浦发银行-更名")
        assert result is True

        holding = db.get_holding(holding_id)
        assert holding is not None
        assert holding["stock_name"] == "浦发银行-更名"
    finally:
        if original_data_dir:
            os.environ["DATA_DIR"] = original_data_dir
        else:
            os.environ.pop("DATA_DIR", None)
        shutil.rmtree(temp_dir)


if __name__ == "__main__":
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

    print("\n✅ All tests passed!")
