import os
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(os.environ["HBNTORY_APP_ROOT"]) / "backoffice"))
from app.admin_users import clean_username
from app.db.stock import InvalidQuantity, check_quantity
from app.errors import APIError


def test_backend_clean_username_trims():
    assert clean_username("  qa-employee  ") == "qa-employee"


@pytest.mark.parametrize("value", [" ab ", None])
def test_backend_clean_username_rejects_invalid_values(value):
    with pytest.raises(APIError) as error:
        clean_username(value)
    assert error.value.status_code == 400
    assert error.value.error == "invalid_input"


def test_data_check_quantity_accepts_positive_int():
    assert check_quantity(3) is None


@pytest.mark.parametrize("value", [0, -1, True, "3", 1.5])
def test_data_check_quantity_rejects_invalid_values(value):
    with pytest.raises(InvalidQuantity):
        check_quantity(value)
