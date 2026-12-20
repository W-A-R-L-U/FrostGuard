
from datetime import datetime
from pydantic import BaseModel, Field, model_validator, field_validator
from typing import Any


class ConnectionRequest(BaseModel):
    first_train_arrival: datetime
    second_train_departure: datetime

    minimum_transfer_minutes: int = Field(ge=0, le=180)
    reported_delay_minutes: int = Field(ge=0, le=1440)

    update_age_minutes: int = Field(ge=0, le=1440)
    source_reliability: float = Field(default=0.7, ge=0, le=1)

    @model_validator(mode="after")
    def validate_times(self):
        if self.first_train_arrival.tzinfo is None:
            raise ValueError("First arrival must include a timezone")

        if self.second_train_departure.tzinfo is None:
            raise ValueError("Second departure must include a timezone")

        if self.second_train_departure <= self.first_train_arrival:
            raise ValueError("Second departure must follow first arrival")

        return self


class ConnectionAnalysis(BaseModel):
    scheduled_transfer_gap_minutes: float
    required_transfer_minutes: int
    reported_delay_minutes: int

    nominal_margin_minutes: float
    uncertainty_buffer_minutes: float
    conservative_margin_minutes: float

    risk_level: str
    connection_status: str
    data_confidence_percent: float
    recommendation: str


class TrainService(BaseModel):
    train_number: str
    train_name: str
    origin: str
    destination: str
    departure_time: datetime
    arrival_time: datetime

class AlternativeServiceRequest(BaseModel):
    actual_arrival_time: datetime
    minimum_transfer_minutes: int = Field(ge=0, le=180)
    origin: str
    destination: str
    services: list[TrainService]
    limit: int = Field(default=5, ge=1, le=10)

class AlternativeServiceResult(BaseModel):
    ready_time: datetime
    alternatives: list[TrainService]
    message: str

class AgentChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    context: dict[str, Any] | None = None

class AgentChatResponse(BaseModel):
    response: str


class NTESAlternativeRequest(BaseModel):
    origin: str = Field(min_length=2, max_length=10)
    destination: str = Field(min_length=2, max_length=10)
    ready_time: datetime
    limit: int = Field(default=5, ge=1, le=20)
    search_days: int = Field(default=3, ge=1, le=7)

    @field_validator("ready_time")
    @classmethod
    def validate_ready_time(cls, value):
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("ready_time must include timezone information")
        return value


class ConnectionProtectionRequest(ConnectionRequest):
    origin: str = Field(min_length=2, max_length=10)
    destination: str = Field(min_length=2, max_length=10)
    alternative_limit: int = Field(default=5, ge=1, le=20)
    search_days: int = Field(default=3, ge=1, le=7)
    first_train_number: str | None = Field(
        default=None,
        min_length=1,
        max_length=10,
    )


class ConnectionProtectionResponse(BaseModel):
    analysis: ConnectionAnalysis
    alternatives_searched: bool
    alternative_search_status: str
    alternatives: dict[str, Any] | None = None
    message: str
    live_data_source: str | None = None
    live_train_status: dict[str, Any] | None = None
    interchange_station_delay: int | None = None
    live_data_freshness_seconds: int | None = None
