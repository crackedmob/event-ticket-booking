"""Money stores prices as whole cents so arithmetic never suffers float rounding."""

from decimal import Decimal

import pytest

from app.db.types import Money


def test_price_is_stored_as_whole_cents():
    assert Money().process_bind_param(Decimal("499.50"), None) == 49950


def test_price_read_back_is_an_exact_decimal():
    loaded = Money().process_result_value(49950, None)

    assert loaded == Decimal("499.50")
    assert isinstance(loaded, Decimal)


def test_small_and_zero_prices_survive_the_round_trip():
    column_type = Money()

    assert column_type.process_result_value(
        column_type.process_bind_param(Decimal("0.05"), None), None
    ) == Decimal("0.05")
    assert column_type.process_result_value(
        column_type.process_bind_param(Decimal("0"), None), None
    ) == Decimal("0")


def test_more_than_two_decimal_places_is_rejected():
    with pytest.raises(ValueError):
        Money().process_bind_param(Decimal("10.505"), None)


def test_none_passes_through_both_ways():
    column_type = Money()

    assert column_type.process_bind_param(None, None) is None
    assert column_type.process_result_value(None, None) is None
