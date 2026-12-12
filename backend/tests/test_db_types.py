"""UTCDateTime keeps every stored datetime in UTC, even though SQLite has no time zones."""

from datetime import UTC, datetime, timedelta, timezone

import pytest

from app.db.types import UTCDateTime

IST = timezone(timedelta(hours=5, minutes=30))


def test_aware_datetime_is_stored_as_naive_utc():
    stored = UTCDateTime().process_bind_param(datetime(2026, 12, 25, 18, 0, tzinfo=IST), None)

    assert stored == datetime(2026, 12, 25, 12, 30)
    assert stored.tzinfo is None


def test_naive_datetime_is_rejected():
    with pytest.raises(ValueError):
        UTCDateTime().process_bind_param(datetime(2026, 12, 25, 18, 0), None)


def test_value_read_back_is_aware_utc():
    loaded = UTCDateTime().process_result_value(datetime(2026, 12, 25, 12, 30), None)

    assert loaded == datetime(2026, 12, 25, 12, 30, tzinfo=UTC)
    assert loaded.tzinfo is not None


def test_none_passes_through_both_ways():
    column_type = UTCDateTime()

    assert column_type.process_bind_param(None, None) is None
    assert column_type.process_result_value(None, None) is None
