from datetime import timedelta

from app.models.schemas import (
    AlternativeServiceRequest,
    AlternativeServiceResult,
)


def find_alternatives(
    data: AlternativeServiceRequest,
) -> AlternativeServiceResult:

    ready_time = data.actual_arrival_time + timedelta(
        minutes=data.minimum_transfer_minutes
    )

    alternatives = [
        service
        for service in data.services
        if service.origin.casefold() == data.origin.casefold()
        and service.destination.casefold() == data.destination.casefold()
        and service.departure_time >= ready_time
        and service.arrival_time > service.departure_time
    ]

    alternatives.sort(key=lambda service: service.departure_time)
    alternatives = alternatives[:data.limit]

    message = (
        f"Found {len(alternatives)} alternative service(s)."
        if alternatives
        else "No suitable alternative services found."
    )

    return AlternativeServiceResult(
        ready_time=ready_time,
        alternatives=alternatives,
        message=message,
    )