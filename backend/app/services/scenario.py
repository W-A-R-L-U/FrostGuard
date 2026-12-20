from datetime import datetime, timedelta, timezone

from app.models.schemas import (
    ConnectionRequest,
    AlternativeServiceRequest,
    TrainService,
)
from app.core.connection_engine import analyze_connection
from app.core.alternative_engine import find_alternatives


SCENARIOS = {
    "safe": {
        "title": "Safe connection",
        "description": "The first train has a small delay, but there is sufficient transfer time.",
        "gap": 60,
        "delay": 5,
        "update_age": 5,
        "reliability": 0.95,
    },
    "delayed": {
        "title": "Delayed first train",
        "description": "A significant delay puts the connecting train at high risk.",
        "gap": 35,
        "delay": 20,
        "update_age": 8,
        "reliability": 0.90,
    },
    "stale": {
        "title": "Stale train information",
        "description": "The reported train status has not been updated recently.",
        "gap": 60,
        "delay": 5,
        "update_age": 240,
        "reliability": 0.90,
    },
    "missed": {
        "title": "Missed connection",
        "description": "The first train arrives too late for the connecting service.",
        "gap": 30,
        "delay": 35,
        "update_age": 10,
        "reliability": 0.90,
    },
}


def list_scenarios():
    return [
        {
            "id": scenario_id,
            "title": scenario["title"],
            "description": scenario["description"],
        }
        for scenario_id, scenario in SCENARIOS.items()
    ]


def run_scenario(scenario_id: str):
    scenario = SCENARIOS.get(scenario_id)

    if scenario is None:
        return None

    now = datetime.now(timezone.utc).replace(second=0, microsecond=0)
    scheduled_arrival = now + timedelta(hours=1)

    connection_request = ConnectionRequest(
        first_train_arrival=scheduled_arrival,
        second_train_departure=scheduled_arrival
        + timedelta(minutes=scenario["gap"]),
        minimum_transfer_minutes=8,
        reported_delay_minutes=scenario["delay"],
        update_age_minutes=scenario["update_age"],
        source_reliability=scenario["reliability"],
    )

    analysis = analyze_connection(connection_request)

    alternatives = None

    if analysis.risk_level in ("HIGH", "CRITICAL") or analysis.connection_status == "MISSED":
        actual_arrival = scheduled_arrival + timedelta(
            minutes=scenario["delay"]
        )

        services = [
            TrainService(
                train_number="201",
                train_name="Coastal Express",
                origin="Central Junction",
                destination="Harbor City",
                departure_time=scheduled_arrival + timedelta(minutes=60),
                arrival_time=scheduled_arrival + timedelta(minutes=180),
            ),
            TrainService(
                train_number="202",
                train_name="Intercity Express",
                origin="Central Junction",
                destination="Harbor City",
                departure_time=scheduled_arrival + timedelta(minutes=120),
                arrival_time=scheduled_arrival + timedelta(minutes=240),
            ),
        ]

        alternative_request = AlternativeServiceRequest(
            actual_arrival_time=actual_arrival,
            minimum_transfer_minutes=8,
            origin="Central Junction",
            destination="Harbor City",
            services=services,
        )

        alternatives = find_alternatives(alternative_request)

    return {
        "scenario_id": scenario_id,
        "title": scenario["title"],
        "data_source": "SIMULATED",
        "connection_analysis": analysis,
        "alternatives": alternatives,
        "data_warning": (
            f"Train status is {scenario['update_age']} minutes old."
            if scenario["update_age"] >= 60
            else None
        ),
    }