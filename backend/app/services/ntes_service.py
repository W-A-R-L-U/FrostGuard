import logging
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from ntes import NTESClient
import copy
from threading import RLock
from time import monotonic

IST = ZoneInfo("Asia/Kolkata")
logger = logging.getLogger(__name__)

class NTESService:
    MAX_CANDIDATES = 80
    _cache = {}
    _cache_lock = RLock()

    CACHE_TTLS = {
        "trains_between": 600,
        "train_info": 300,
        "schedule": 1800,
    }
    def __init__(self):
        self.client = NTESClient(timeout=5, retries=1)

    @classmethod
    def _cached_request(cls, key: tuple, ttl: int, request):
        now = monotonic()

        with cls._cache_lock:
            cached = cls._cache.get(key)

            if cached and cached["expires_at"] > now:
                logger.debug("NTES cache hit: %s", key)
                return copy.deepcopy(cached["data"])

        # Exceptions are not cached.
        result = request()

        with cls._cache_lock:
            cls._cache[key] = {
                "data": copy.deepcopy(result),
                "expires_at": monotonic() + ttl,
            }

        logger.debug("NTES cache miss: %s", key)
        return result

    @staticmethod
    def _journey_datetime(
        journey_date: date,
        day_number: int,
        clock_time: str,
    ) -> datetime:
        if not clock_time:
            raise ValueError("Schedule time is missing")

        hours, minutes = map(int, clock_time.split(":"))
        journey_day = journey_date + timedelta(days=day_number - 1)

        return datetime.combine(
            journey_day,
            time(hours, minutes),
            tzinfo=IST,
        )

    @staticmethod
    def _runs_on(day_string: str, journey_date: date) -> bool:
        if not day_string:
            return False

        if day_string.strip().lower() == "daily":
            return True

        weekday = journey_date.strftime("%a").lower()

        operating_days = {
            day.strip().lower()
            for day in day_string.split(",")
        }

        return weekday in operating_days

    def get_train_segment(
        self,
        train_number: str,
        origin: str,
        destination: str,
        journey_date: date,
    ) -> dict:
        date_string = journey_date.strftime("%d-%b-%Y")
        schedule = self._cached_request(
            ("schedule", str(train_number), date_string),
            self.CACHE_TTLS["schedule"],
            lambda: self.client.schedule(train_number, date_string),
        )
        stops = schedule.get("stations", [])

        origin_index = next(
            (
                i for i, stop in enumerate(stops)
                if stop.get("StationCode", "").upper() == origin.upper()
            ),
            None,
        )

        destination_index = next(
            (
                i for i, stop in enumerate(stops)
                if stop.get("StationCode", "").upper() == destination.upper()
            ),
            None,
        )

        if origin_index is None or destination_index is None:
            raise ValueError("Origin or destination not found in train schedule")

        if destination_index <= origin_index:
            raise ValueError("Destination must occur after origin")

        origin_stop = stops[origin_index]
        destination_stop = stops[destination_index]

        departure = self._journey_datetime(
            journey_date,
            int(origin_stop["Day"]),
            origin_stop["STD"],
        )

        arrival = self._journey_datetime(
            journey_date,
            int(destination_stop["Day"]),
            destination_stop["STA"],
        )

        return {
            "train_number": str(train_number),
            "train_name": schedule.get("TrainName", ""),
            "origin": origin.upper(),
            "destination": destination.upper(),
            "departure_time": departure,
            "arrival_time": arrival,
            "operating_days_at_origin": origin_stop.get("DayOfRun", ""),
            "operating_days_at_destination": destination_stop.get("DayOfRun", ""),
            "journey_start_date": journey_date,
            "data_source": "NTES_SCHEDULE",
        }

    def find_alternative_services(
        self,
        origin: str,
        destination: str,
        ready_time: datetime,
        limit: int = 5,
        search_days: int = 3,
    ) -> dict:
        if ready_time.tzinfo is None:
            raise ValueError("ready_time must be timezone-aware")

        ready_time = ready_time.astimezone(IST)
        latest_departure = ready_time + timedelta(days=search_days)

        response = self._cached_request(
            ("trains_between", origin.upper(), destination.upper()),
            self.CACHE_TTLS["trains_between"],
            lambda: self.client.trains_between(origin, destination),
        )
        all_candidates = response.get("Trains", [])

        prefiltered_candidates = [
            candidate
            for candidate in all_candidates
            if self._candidate_may_run_after(
                candidate,
                ready_time,
                latest_departure,
            )
        ]

        # Estimate departure dates and prioritize candidates chronologically.
        ordered_candidates = [
            (
                self._candidate_departure_estimate(
                    candidate,
                    ready_time,
                    latest_departure,
                ),
                candidate,
            )
            for candidate in prefiltered_candidates
        ]

        # Candidates with incomplete timetable information are checked first.
        ordered_candidates.sort(
            key=lambda item: (
                item[0] is not None,
                item[0] or ready_time,
            )
        )

        alternatives = []
        skipped = []
        candidates_checked = 0
        stopped_early = False

        for estimated_departure, candidate in ordered_candidates:

            alternatives.sort(
                key=lambda item: item["departure_time"]
            )

            train_number = str(candidate.get("TrainNumber", ""))

            if not train_number:
                continue

            candidates_checked += 1

            try:
                info = self._cached_request(
                    ("train_info", train_number),
                    self.CACHE_TTLS["train_info"],
                    lambda: self.client.train_info(train_number),
                )
                instances = info.get("vInstanceList", [])
                eligible_segments = []

                for instance in instances:
                    try:
                        start_date = datetime.strptime(
                            instance["startDate"], "%d-%b-%Y"
                        ).date()

                        segment = self.get_train_segment(
                            train_number,
                            origin,
                            destination,
                            start_date,
                        )

                        departure = segment["departure_time"]
                        arrival = segment["arrival_time"]

                        if departure < ready_time:
                            continue

                        if departure > latest_departure:
                            continue

                        if not self._runs_on(
                            segment["operating_days_at_origin"],
                            departure.date(),
                        ):
                            continue

                        if arrival <= departure:
                            continue

                        eligible_segments.append(segment)

                    except Exception as exc:
                        logger.debug(
                            "Could not process instance %s for train %s: %s",
                            instance.get("startDate"),
                            train_number,
                            exc,
                        )

                if eligible_segments:
                    earliest = min(
                        eligible_segments,
                        key=lambda item: item["departure_time"],
                    )
                    alternatives.append(earliest)

                else:
                    skipped.append({
                        "train_number": train_number,
                        "reason": "No eligible journey instance found",
                    })

            except Exception as exc:
                skipped.append({
                    "train_number": train_number,
                    "reason": str(exc),
                })

                logger.warning(
                    "Skipping train %s: %s",
                    train_number,
                    exc,
                )

        alternatives.sort(
            key=lambda item: item["departure_time"]
        )

        lookup_errors = [
            item for item in skipped
            if item["reason"] != "No eligible journey instance found"
        ]
        logger.info("===== FROSTGUARD ALTERNATIVE SEARCH =====")
        logger.info("Candidates checked: %s", candidates_checked)
        logger.info("Prefiltered candidates: %s", len(prefiltered_candidates))
        logger.info("Search complete: %s", not stopped_early and candidates_checked == len(prefiltered_candidates))
        logger.info("Ranking complete: %s", stopped_early and len(alternatives) >= limit and len(lookup_errors) == 0)
        logger.info("Stopped early: %s", stopped_early)
        logger.info("Alternatives found: %s", len(alternatives))
        logger.info("Lookup errors: %s", len(lookup_errors))
        logger.info("========================================")
        return {
            "origin": origin.upper(),
            "destination": destination.upper(),
            "ready_time": ready_time,
            "alternatives": alternatives[:limit],
            "total_found": len(alternatives),
            "returned_count": min(len(alternatives), limit),
            "candidate_count": len(all_candidates),
            "prefiltered_count": len(prefiltered_candidates),
            "candidates_checked": candidates_checked,
            "search_complete": (
                not stopped_early
                and candidates_checked == len(prefiltered_candidates)
            ),
            "ranking_complete": (
                stopped_early
                and len(alternatives) >= limit
                and len(lookup_errors) == 0
            ),
            "stopped_early": stopped_early,
            "skipped_count": len(skipped),
            "lookup_error_count": len(lookup_errors),
            "skipped_samples": lookup_errors[:5],
            "data_source": "NTES_SCHEDULE",
        }

    @staticmethod
    def _candidate_may_run_after(
        candidate: dict,
        ready_time: datetime,
        latest_departure: datetime,
    ) -> bool:
        clock = candidate.get("DepTimeFrom", "")
        operating_days = candidate.get("DayOfRun", "")

        # If timetable information is incomplete, don't discard the train.
        if not clock or not operating_days:
            return True

        try:
            hours, minutes = map(int, clock.split(":"))
            departure_time = time(hours, minutes)
        except (ValueError, TypeError):
            return True

        current_date = ready_time.date()
        last_date = latest_departure.date()

        while current_date <= last_date:
            departure = datetime.combine(
                current_date,
                departure_time,
                tzinfo=IST,
            )

            if (
                ready_time <= departure <= latest_departure
                and NTESService._runs_on(operating_days, current_date)
            ):
                return True

            current_date += timedelta(days=1)

        return False

    @staticmethod
    def _candidate_departure_estimate(
        candidate: dict,
        ready_time: datetime,
        latest_departure: datetime,
    ) -> datetime | None:
        clock = candidate.get("DepTimeFrom", "")
        operating_days = candidate.get("DayOfRun", "")

        if not clock or not operating_days:
            return None

        try:
            hours, minutes = map(int, clock.split(":"))
            departure_time = time(hours, minutes)
        except (ValueError, TypeError):
            return None

        current_date = ready_time.date()

        while current_date <= latest_departure.date():
            departure = datetime.combine(
                current_date,
                departure_time,
                tzinfo=IST,
            )

            if (
                ready_time <= departure <= latest_departure
                and NTESService._runs_on(operating_days, current_date)
            ):
                return departure

            current_date += timedelta(days=1)

        return None

