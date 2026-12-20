
import logging
from datetime import timedelta

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    ConnectionRequest,
    ConnectionAnalysis,
    ConnectionProtectionRequest,
    ConnectionProtectionResponse,
)
from app.core.connection_engine import analyze_connection
from app.services.ntes_service import NTESService
from app.services.railradar_service import RailRadarService, RailRadarError
from time import perf_counter

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/connections",
    tags=["Connections"]
)


@router.post("/analyze", response_model=ConnectionAnalysis)
def analyze(data: ConnectionRequest):
    return analyze_connection(data)


@router.post(
    "/protect",
    response_model=ConnectionProtectionResponse,
)
def protect_connection(data: ConnectionProtectionRequest):
    request_start = perf_counter()
    live_train_status = None
    analysis_data = data
    interchange_station_delay = None
    if data.first_train_number:
        try:
            live_train_status = RailRadarService().get_live_status(
                data.first_train_number
            )
            live_train_summary = {
                key: live_train_status.get(key)
                for key in [
                    "train_number",
                    "train_name",
                    "start_date",
                    "status",
                    "is_live",
                    "tracking_mode",
                    "delay_minutes",
                    "last_updated_at",
                    "update_age_seconds",
                    "update_age_minutes",
                    "current_location",
                    "previous_halt",
                    "next_halt",
                    "exceptions",
                    "source",
                    "api_timestamp",
                ]
            }
            # Always use the actual age of the retrieved data.
            if live_train_status.get("update_age_seconds") is not None:
                update_age_minutes = min(
                    1440,
                    (live_train_status["update_age_seconds"] + 59) // 60
                )

                analysis_data = data.model_copy(
                    update={"update_age_minutes": update_age_minutes}
                )
            else:
                logger.warning(
                    "RailRadar freshness unavailable. Using supplied update age."
                )

            analysis_data = data.model_copy(
                update={
                    "update_age_minutes": update_age_minutes,
                }
            )

            # Verify that the provider data represents genuine live tracking.
            is_actually_live = (
                live_train_status.get("is_live") is True
                and live_train_status.get("status") == "running"
                and live_train_status.get("tracking_mode") != "none"
                and live_train_status["update_age_seconds"] <= 300
            )

            interchange = data.origin.strip().upper()

            station = next(
                (
                    item
                    for item in live_train_status["route"]
                    if (item.get("stationCode") or "").upper() == interchange
                ),
                None,
            )

            # Use the live interchange delay only when tracking is verified.
            if is_actually_live and station:
                station_delay = station.get("delayArrival")

                if station_delay is not None:
                    interchange_station_delay = int(station_delay)

                    analysis_data = analysis_data.model_copy(
                        update={
                            "reported_delay_minutes": max(
                                0, interchange_station_delay
                            )
                        }
                    )
            else:
                logger.warning(
                    "Live tracking unavailable or stale. "
                    "Using fallback delay of %s minutes.",
                    data.reported_delay_minutes,
                )

        except RailRadarError:
            logger.exception(
                "RailRadar lookup failed; using supplied delay and freshness."
            )

    analysis = analyze_connection(analysis_data)

    should_search = (
        analysis.risk_level in {"HIGH", "CRITICAL"}
        or analysis.connection_status == "MISSED"
    )

    if not should_search:
        logger.info(
            "FrostGuard total request time: %.2f seconds",
            perf_counter() - request_start,
        )
        return ConnectionProtectionResponse(
            analysis=analysis,
            alternatives_searched=False,
            alternative_search_status="NOT_REQUIRED",
            alternatives=None,
            live_data_source=(
                "RAILRADAR" if live_train_status else None
            ),
            live_train_status=(
                live_train_status if live_train_status else None
            ),
            interchange_station_delay=interchange_station_delay,
            live_data_freshness_seconds=(
                live_train_status["update_age_seconds"]
                if live_train_status else None
            ),
            message="Your connection is currently within the acceptable risk range. No alternative search was necessary.",
        )

    actual_arrival = (
        data.first_train_arrival
        + timedelta(minutes=analysis_data.reported_delay_minutes)
    )

    ready_time = (
        actual_arrival
        + timedelta(minutes=data.minimum_transfer_minutes)
    )

    try:
        service = NTESService()

        alternatives = service.find_alternative_services(
            origin=data.origin,
            destination=data.destination,
            ready_time=ready_time,
            limit=data.alternative_limit,
            search_days=data.search_days,
        )
        logger.info(
            "FrostGuard total request time: %.2f seconds",
            perf_counter() - request_start,
        )
        return ConnectionProtectionResponse(
            analysis=analysis,
            alternatives_searched=True,
            alternative_search_status=(
                "COMPLETED" if alternatives["search_complete"]
                else "PARTIAL"
            ),
            alternatives=alternatives,
            live_data_source=(
                "RAILRADAR" if live_train_status else None
            ),
            live_train_status=live_train_summary if live_train_status else None,
            interchange_station_delay=interchange_station_delay,
            live_data_freshness_seconds=(
                live_train_status["update_age_seconds"]
                if live_train_status else None
            ),
            message=(
                "Connection risk assessed. Alternative search completed."
                if alternatives["search_complete"]
                else (
                    f"Connection risk assessed. Alternative search is PARTIAL: "
                    f"checked {alternatives.get('candidates_checked', 0)} candidates; "
                    f"more candidates remain unchecked."
                )
            ),
        )

    except Exception:
        logger.exception("Automatic alternative train search failed")
        logger.info(
            "FrostGuard total request time: %.2f seconds",
            perf_counter() - request_start,
        )
        return ConnectionProtectionResponse(
            analysis=analysis,
            alternatives_searched=True,
            alternative_search_status="FAILED",
            alternatives=None,
            live_data_source=(
                "RAILRADAR" if live_train_status else None
            ),
            live_train_status=live_train_status,
            interchange_station_delay=interchange_station_delay,
            live_data_freshness_seconds=(
                live_train_status["update_age_seconds"]
                if live_train_status else None
            ),  
            message="Connection risk was assessed, but the NTES alternative search failed. Please try again.",
        )


@router.get("/train-schedule/{train_number}")
def get_train_interchange_schedule(
    train_number: str,
    station_code: str,
):
    try:
        live_data = RailRadarService().get_live_status(train_number)

        station_code = station_code.strip().upper()

        stop = next(
            (
                item
                for item in live_data["route"]
                if (item.get("stationCode") or "").upper() == station_code
            ),
            None,
        )

        if not stop:
            raise HTTPException(
                status_code=404,
                detail=f"Station {station_code} not found in train {train_number}'s route.",
            )

        scheduled_arrival = stop.get("scheduledArrival")

        if not scheduled_arrival:
            raise HTTPException(
                status_code=404,
                detail=f"Scheduled arrival unavailable at {station_code}.",
            )

        return {
            "train_number": train_number,
            "train_name": live_data["train_name"],
            "journey_start_date": live_data["start_date"],
            "station_code": station_code,
            "station_name": stop.get("stationName"),
            "scheduled_arrival": scheduled_arrival,
            "scheduled_departure": stop.get("scheduledDeparture"),
            "source": "RAILRADAR",
        }

    except RailRadarError as exc:
        raise HTTPException(status_code=502, detail=str(exc))