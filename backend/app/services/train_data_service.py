
from datetime import datetime
from app.data.train_provider import TrainProvider


class TrainDataService:
    def __init__(self, provider: TrainProvider):
        self.provider = provider

    async def get_services(
        self,
        origin: str,
        destination: str,
        travel_date: datetime,
    ):
        return await self.provider.get_services(
            origin=origin,
            destination=destination,
            travel_date=travel_date,
        )

    async def get_train_status(
        self,
        train_number: str,
        travel_date: datetime,
    ):
        return await self.provider.get_train_status(
            train_number=train_number,
            travel_date=travel_date,
        )
