
from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    AlternativeServiceRequest,
    AlternativeServiceResult,
    NTESAlternativeRequest,
)
from app.core.alternative_engine import find_alternatives
from app.services.ntes_service import NTESService

router = APIRouter(
    prefix="/api/v1/services",
    tags=["Alternative Services"],
)


@router.post(
    "/alternatives",
    response_model=AlternativeServiceResult,
)
def get_alternatives(data: AlternativeServiceRequest):
    return find_alternatives(data)


@router.post("/ntes-alternatives")
def get_ntes_alternatives(data: NTESAlternativeRequest):
    try:
        service = NTESService()
        return service.find_alternative_services(
            origin=data.origin,
            destination=data.destination,
            ready_time=data.ready_time,
            limit=data.limit,
            search_days=data.search_days,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"NTES service request failed: {str(exc)}",
        )
