
from typing import Protocol
from datetime import datetime

from app.models.schemas import TrainService


class TrainProvider(Protocol):
    async def get_services(
        self,
        origin: str,
        destination: str,
        travel_date: datetime,
    ) -> list[TrainService]:
        ...

    async def get_train_status(
        self,
        train_number: str,
        travel_date: datetime,
    ) -> dict:
        ...
