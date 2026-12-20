from datetime import datetime

from strands import tool

from app.models.schemas import (
    AlternativeServiceRequest,
    TrainService,
)
from app.core.alternative_engine import find_alternatives


@tool
def find_alternative_trains(
    actual_arrival_time: str,
    minimum_transfer_minutes: int,
    origin: str,
    destination: str,
    services: list[dict],
) -> dict:
    """Find the next suitable connecting train services.

    Use this tool when a passenger may miss their connecting train
    and wants to find alternative services.

    Only return services provided in the input.
    Do not invent train schedules or availability.
    """

    parsed_services = [
        TrainService(**service)
        for service in services
    ]

    request = AlternativeServiceRequest(
        actual_arrival_time=datetime.fromisoformat(actual_arrival_time),
        minimum_transfer_minutes=minimum_transfer_minutes,
        origin=origin,
        destination=destination,
        services=parsed_services,
    )

    result = find_alternatives(request)

    return result.model_dump(mode="json")