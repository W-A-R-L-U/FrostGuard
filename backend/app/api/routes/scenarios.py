from fastapi import APIRouter, HTTPException

from app.services.scenario import list_scenarios, run_scenario

router = APIRouter(
    prefix="/api/v1/scenarios",
    tags=["Scenarios"],
)


@router.get("")
def get_scenarios():
    return {
        "data_source": "SIMULATED",
        "scenarios": list_scenarios(),
    }


@router.get("/{scenario_id}/run")
def execute_scenario(scenario_id: str):
    result = run_scenario(scenario_id)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Scenario not found",
        )

    return result