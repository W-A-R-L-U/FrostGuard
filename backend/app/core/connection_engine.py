
import math

from app.models.schemas import ConnectionRequest, ConnectionAnalysis


def analyze_connection(data: ConnectionRequest) -> ConnectionAnalysis:

    gap = (
        data.second_train_departure - data.first_train_arrival
    ).total_seconds() / 60

    nominal_margin = (
        gap
        - data.minimum_transfer_minutes
        - data.reported_delay_minutes
    )

    uncertainty_buffer = (
        2
        + min(data.update_age_minutes, 180) * 0.08
        + (1 - data.source_reliability) * 10
    )

    conservative_margin = nominal_margin - uncertainty_buffer

    confidence = (
        data.source_reliability
        * 100
        * math.exp(-data.update_age_minutes / 90)
    )

    if nominal_margin < 0:
        risk_level = "CRITICAL"
        status = "MISSED"
        recommendation = (
            "The reported delay exceeds the available transfer margin. "
            "Look for an alternative service."
        )

    elif conservative_margin < 5:
        risk_level = "HIGH"
        status = "AT_RISK"
        recommendation = (
            "Your connection is at high risk. "
            "Prepare an alternative service."
        )

    elif conservative_margin < 15:
        risk_level = "MODERATE"
        status = "TIGHT"
        recommendation = (
            "Your connection may be possible, but monitor the next update."
        )

    else:
        risk_level = "LOW"
        status = "FEASIBLE"
        recommendation = (
            "Your connection currently has a reasonable transfer margin."
        )

    return ConnectionAnalysis(
        scheduled_transfer_gap_minutes=round(gap, 2),
        required_transfer_minutes=data.minimum_transfer_minutes,
        reported_delay_minutes=data.reported_delay_minutes,
        nominal_margin_minutes=round(nominal_margin, 2),
        uncertainty_buffer_minutes=round(uncertainty_buffer, 2),
        conservative_margin_minutes=round(conservative_margin, 2),
        risk_level=risk_level,
        connection_status=status,
        data_confidence_percent=round(confidence, 2),
        recommendation=recommendation
    )
