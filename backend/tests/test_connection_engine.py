
from datetime import datetime, timedelta, timezone

from app.models.schemas import ConnectionRequest
from app.core.connection_engine import analyze_connection


def test_high_risk_connection():
    arrival = datetime(2026, 12, 19, 6, 0, tzinfo=timezone.utc)

    data = ConnectionRequest(
        first_train_arrival=arrival,
        second_train_departure=arrival + timedelta(minutes=25),
        minimum_transfer_minutes=8,
        reported_delay_minutes=12,
        update_age_minutes=25,
        source_reliability=0.7
    )

    result = analyze_connection(data)

    assert result.nominal_margin_minutes == 5
    assert result.risk_level == "HIGH"
    assert result.connection_status == "AT_RISK"


def test_safe_connection():
    arrival = datetime(2026, 12, 19, 6, 0, tzinfo=timezone.utc)

    data = ConnectionRequest(
        first_train_arrival=arrival,
        second_train_departure=arrival + timedelta(minutes=90),
        minimum_transfer_minutes=8,
        reported_delay_minutes=5,
        update_age_minutes=5,
        source_reliability=0.95
    )

    result = analyze_connection(data)

    assert result.risk_level == "LOW"
    assert result.connection_status == "FEASIBLE"
