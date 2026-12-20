from datetime import datetime

from strands import tool

from app.models.schemas import ConnectionRequest
from app.core.connection_engine import analyze_connection
import logging

logger = logging.getLogger(__name__)

def parse_timestamp(value: str) -> datetime:
    try:
        result = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError(
            f"Invalid timestamp: {value}. "
            "Use YYYY-MM-DDTHH:MM:SS+05:30 format."
        )

    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError(
            "Timestamp must include a timezone offset, "
            "for example +05:30."
        )

    return result

@tool
def analyze_train_connection(
    first_train_arrival: str,
    second_train_departure: str,
    minimum_transfer_minutes: int,
    reported_delay_minutes: int,
    update_age_minutes: int,
    source_reliability: float,
) -> dict:
    """Calculate the risk of missing a connecting train.

    Use this tool whenever the user asks whether they can catch
    a connecting train or wants a connection risk assessment.

    All timestamps must include timezone information.
    """
    logger.info("TOOL INVOKED: analyze_train_connection")
    logger.info(
        "Arguments: arrival=%s, departure=%s, transfer=%s, delay=%s, update_age=%s, reliability=%s",
        first_train_arrival,
        second_train_departure,
        minimum_transfer_minutes,
        reported_delay_minutes,
        update_age_minutes,
        source_reliability,
    )

    request = ConnectionRequest(
        first_train_arrival=parse_timestamp(first_train_arrival),
        second_train_departure=parse_timestamp(second_train_departure),
        minimum_transfer_minutes=minimum_transfer_minutes,
        reported_delay_minutes=reported_delay_minutes,
        update_age_minutes=update_age_minutes,
        source_reliability=source_reliability,
    )
    

    result = analyze_connection(request)
    logger.info("TOOL RESULT: %s", result.model_dump(mode="json"))
    return result.model_dump(mode="json")