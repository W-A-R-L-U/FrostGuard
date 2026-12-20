from datetime import datetime, timedelta, timezone

from app.core.alternative_engine import find_alternatives
from app.models.schemas import (
    AlternativeServiceRequest,
    TrainService,
)


def test_finds_next_available_service():
    arrival = datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)

    services = [
        TrainService(
            train_number="101",
            train_name="Express A",
            origin="Station A",
            destination="Station B",
            departure_time=arrival + timedelta(minutes=5),
            arrival_time=arrival + timedelta(hours=2),
        ),
        TrainService(
            train_number="102",
            train_name="Express B",
            origin="Station A",
            destination="Station B",
            departure_time=arrival + timedelta(minutes=30),
            arrival_time=arrival + timedelta(hours=3),
        ),
    ]

    request = AlternativeServiceRequest(
        actual_arrival_time=arrival,
        minimum_transfer_minutes=10,
        origin="Station A",
        destination="Station B",
        services=services,
    )

    result = find_alternatives(request)

    assert len(result.alternatives) == 1
    assert result.alternatives[0].train_number == "102"


def test_returns_empty_when_no_alternative_exists():
    arrival = datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)

    request = AlternativeServiceRequest(
        actual_arrival_time=arrival,
        minimum_transfer_minutes=10,
        origin="Station A",
        destination="Station B",
        services=[],
    )

    result = find_alternatives(request)

    assert result.alternatives == []
    assert "No suitable" in result.message