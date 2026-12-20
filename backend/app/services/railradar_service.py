
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv


load_dotenv(Path(__file__).resolve().parents[2] / ".env")

BASE_URL = "https://api.railradar.in/v1"


class RailRadarError(Exception):
    pass


class RailRadarService:
    def __init__(self):
        self.api_key = os.getenv("RAILRADAR_API_KEY")

        if not self.api_key:
            raise RailRadarError("RailRadar API key is not configured.")

        self.timeout = 20.0

    def get_live_status(
        self,
        train_number: str,
        authoritative: bool = True,
    ) -> dict[str, Any]:

        url = f"{BASE_URL}/trains/{train_number}/live"

        try:
            response = httpx.get(
                url,
                headers={
                    "Authorization": f"Bearer {self.api_key}"
                },
                params={"authoritative": str(authoritative).lower()},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()

        except httpx.TimeoutException:
            raise RailRadarError("RailRadar request timed out.")

        except httpx.HTTPStatusError as exc:
            raise RailRadarError(
                f"RailRadar returned HTTP {exc.response.status_code}."
            )

        except (httpx.RequestError, ValueError):
            raise RailRadarError("Unable to retrieve valid RailRadar data.")

        if not payload.get("success"):
            raise RailRadarError(
                "RailRadar could not provide live train information."
            )

        data = payload.get("data")

        if not isinstance(data, dict):
            raise RailRadarError("RailRadar returned an invalid data structure.")

        last_updated_at = data.get("lastUpdatedAt")
        age_seconds = None

        if last_updated_at:
            try:
                updated_time = datetime.fromisoformat(
                    last_updated_at.replace("Z", "+00:00")
                )

                if updated_time.tzinfo is None:
                    raise ValueError("Timestamp is missing timezone information.")

                age_seconds = max(
                    0,
                    (
                        datetime.now(timezone.utc)
                        - updated_time.astimezone(timezone.utc)
                    ).total_seconds(),
                )

            except (ValueError, TypeError):
                raise RailRadarError("Invalid lastUpdatedAt timestamp.")

        return {
            "train_number": data.get("trainNumber"),
            "train_name": data.get("trainName"),
            "start_date": data.get("startDate"),
            "status": data.get("status"),
            "is_live": data.get("isLive"),
            "tracking_mode": data.get("trackingMode"),
            "delay_minutes": data.get("delayMinutes"),
            "last_updated_at": last_updated_at,
            "update_age_seconds": round(age_seconds) if age_seconds is not None else None,
            "update_age_minutes": round(age_seconds / 60, 2) if age_seconds is not None else None,
            "current_location": data.get("currentLocation"),
            "previous_halt": data.get("previousHalt"),
            "next_halt": data.get("nextHalt"),
            "route": data.get("route", []),
            "exceptions": data.get("exceptions", []),
            "source": payload.get("meta", {}).get("source"),
            "api_timestamp": payload.get("meta", {}).get("timestamp"),
        }
