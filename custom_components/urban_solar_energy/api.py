"""Validated, privacy-conscious client for the Urban Solar customer portal."""

from __future__ import annotations

import base64
import json
import logging
from collections.abc import Callable
from datetime import UTC, date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any
from urllib.parse import quote
from uuid import uuid4

import aiohttp

API_URL = "https://espace-client.urbansolar.energy/api"
FIRST_DATA_DATE = "2025-01-01"
_LOGGER = logging.getLogger(__name__)
_CENT = Decimal("0.01")
_KWH = Decimal("0.001")
_ZERO = Decimal(0)
_AUTH_CODES = frozenset(
    {"UNAUTHENTICATED", "UNAUTHORIZED", "FORBIDDEN", "AUTHENTICATION_ERROR"}
)
_NON_INJECTION_TYPES = frozenset({"CONSUMPTION", "WITHDRAWAL"})

QUERY = """
query Data($pdl: String!, $startDate: DateTime!, $endDate: DateTime!) {
  # Get daily injection indexes (production data in Wh)
  getInjectionIndexes(pdl: $pdl, startDate: $startDate, endDate: $endDate) {
    d  # Date of the reading
    c { c v }  # Counters: c = counter ID, v = value in Wh
  }
  # Get BMS (Buyback Market System) pricing periods
  getBMSPricing { startDate endDate price }
  # Get consumption/injection data from the last year (for wallet calculation)
  getBMSInjectionFromLastYear(pdlId: $pdl) {
    consumptions {
      startDate
      endDate
      consumptions { volume notInvoicedVolume type price isInvoiced }
    }
  }
}
"""


class UrbanSolarApiError(Exception):
    """A safe, local error message; never include a remote body or credentials."""


class UrbanSolarAuthenticationError(UrbanSolarApiError):
    """The provider rejected the credentials or session."""


def _number(value: Any) -> Decimal:
    """Parse a finite API number without echoing invalid input."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise UrbanSolarApiError("Invalid numeric data from Urban Solar")
    try:
        result = Decimal(str(value))
    except InvalidOperation:
        raise UrbanSolarApiError("Invalid numeric data from Urban Solar") from None
    if not result.is_finite() or abs(result) > Decimal("1e18"):
        raise UrbanSolarApiError("Invalid numeric data from Urban Solar")
    return result


def _day(value: Any) -> date:
    """Parse an API calendar date without exposing its value in an error."""
    if not isinstance(value, str):
        raise UrbanSolarApiError("Invalid date data from Urban Solar")
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        raise UrbanSolarApiError("Invalid date data from Urban Solar") from None


def _rounded(value: Decimal, quantum: Decimal) -> float:
    """Round once after summing, using explicit decimal half-up rounding."""
    return float(value.quantize(quantum, rounding=ROUND_HALF_UP))


class UrbanSolarClient:
    """Read injection and pricing data with a dedicated aiohttp session."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        email: str,
        password: str,
        pdl: str,
        *,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        """Accept an injectable clock; the integration passes HA's local clock."""
        self._session = session
        self._email = email
        self._password = password
        self._pdl = pdl
        self._session_id = str(uuid4())
        self._now = now or (lambda: datetime.now(UTC))

    async def async_fetch(self) -> dict[str, Any]:
        """Authenticate, fetch and aggregate; log no PDL, payload or account data."""
        _LOGGER.debug("Fetching Urban Solar data")
        await self._async_login()
        today = self._now().date()
        payload = {
            "operationName": "Data",
            "variables": {
                "pdl": self._pdl,
                "startDate": f"{FIRST_DATA_DATE}T00:00:00.000Z",
                "endDate": f"{today.isoformat()}T23:59:59.000Z",
            },
            "query": QUERY,
        }
        try:
            async with self._session.post(
                f"{API_URL}/graphql",
                headers=self._headers(),
                data=json.dumps(payload, allow_nan=False),
                timeout=aiohttp.ClientTimeout(total=30),
                allow_redirects=False,
            ) as response:
                self._check_status(response.status)
                # Do not inherit HA's optional native JSON decoder for cloud input.
                result = await response.json(loads=json.loads)
        except aiohttp.ClientError, TimeoutError, ValueError:
            # aiohttp exceptions can contain request headers or server messages.
            raise UrbanSolarApiError("Unable to retrieve Urban Solar data") from None
        if not isinstance(result, dict):
            raise UrbanSolarApiError("Invalid response from Urban Solar")
        if errors := result.get("errors"):
            if not isinstance(errors, list):
                raise UrbanSolarApiError("Invalid response from Urban Solar")
            for error in errors:
                extensions = (
                    error.get("extensions") if isinstance(error, dict) else None
                )
                code = extensions.get("code") if isinstance(extensions, dict) else None
                if isinstance(code, str) and code in _AUTH_CODES:
                    raise UrbanSolarAuthenticationError(
                        "Urban Solar authentication required"
                    )
            raise UrbanSolarApiError("Urban Solar returned a GraphQL error")
        data = result.get("data")
        if not isinstance(data, dict):
            raise UrbanSolarApiError("Invalid response from Urban Solar")
        return self._aggregate(data, today=today)

    async def _async_login(self) -> None:
        """Log in without persistent-login cookies or credential-bearing redirects."""
        # Preserve the portal's existing percent-encoding convention.
        raw = f"{self._email}:{quote(self._password, safe='')}"
        authorization = base64.b64encode(raw.encode("utf-8")).decode("ascii")
        headers = self._headers() | {"Authorization": f"Basic {authorization}"}
        try:
            async with self._session.post(
                f"{API_URL}/login",
                headers=headers,
                data=json.dumps({"rememberMe": False}),
                timeout=aiohttp.ClientTimeout(total=30),
                allow_redirects=False,
            ) as response:
                self._check_status(response.status)
        except aiohttp.ClientError, TimeoutError:
            raise UrbanSolarApiError("Unable to connect to Urban Solar") from None

    @staticmethod
    def _check_status(status: int) -> None:
        """Accept only successful HTTP responses; never follow redirects."""
        if status in (401, 403):
            raise UrbanSolarAuthenticationError("Urban Solar authentication required")
        if status == 429:
            raise UrbanSolarApiError("Urban Solar rate limit reached; retry later")
        if not 200 <= status < 300:
            raise UrbanSolarApiError("Urban Solar request failed")

    def _headers(self) -> dict[str, str]:
        """Return nonsensitive defaults; Authorization is added only for login."""
        return {"Content-Type": "application/json", "X-Session-Id": self._session_id}

    def _aggregate(
        self, data: dict[str, Any], *, today: date | None = None
    ) -> dict[str, Any]:
        """Keep unknown values unknown and value each day's actual injection."""
        today = today or self._now().date()
        readings = data.get("getInjectionIndexes")
        pricing = data.get("getBMSPricing")
        if not isinstance(readings, list) or not isinstance(pricing, list):
            raise UrbanSolarApiError("Incomplete response from Urban Solar")
        # Validate even unused pricing periods, so malformed data cannot look valid.
        for item in pricing:
            if not isinstance(item, dict):
                raise UrbanSolarApiError("Invalid pricing data from Urban Solar")
            start = _day(item.get("startDate"))
            end = _day(item["endDate"]) if item.get("endDate") is not None else None
            if end is not None and end < start:
                raise UrbanSolarApiError("Invalid pricing data from Urban Solar")
            if item.get("price") is not None:
                _number(item["price"])
        current_price = self._price_for_day(pricing, today.isoformat())
        months: dict[str, dict[str, Any]] = {}
        last_measurement: date | None = None
        missing_measurements = 0
        missing_prices = 0
        for reading in readings:
            if not isinstance(reading, dict):
                raise UrbanSolarApiError("Invalid measurement data from Urban Solar")
            day = _day(reading.get("d"))
            if day > today:
                raise UrbanSolarApiError("Future measurement returned by Urban Solar")
            month = day.strftime("%Y-%m")
            values = months.setdefault(
                month,
                {
                    "energy": _ZERO,
                    "value": _ZERO,
                    "production_complete": True,
                    "valuation_complete": True,
                },
            )
            counters = reading.get("c")
            if counters is not None and not isinstance(counters, list):
                raise UrbanSolarApiError("Invalid measurement data from Urban Solar")
            complete = bool(counters)
            energy = _ZERO
            for counter in counters or []:
                if not isinstance(counter, dict):
                    raise UrbanSolarApiError(
                        "Invalid measurement data from Urban Solar"
                    )
                if counter.get("v") is None:
                    complete = False
                else:
                    value = _number(counter["v"])
                    if value < 0:
                        raise UrbanSolarApiError(
                            "Invalid measurement data from Urban Solar"
                        )
                    energy += value / 1000
            values["energy"] += energy
            if complete:
                last_measurement = (
                    max(last_measurement, day) if last_measurement else day
                )
            if not complete:
                missing_measurements += 1
                values["production_complete"] = False
                values["valuation_complete"] = False
            price = self._price_for_day(pricing, day.isoformat())
            if price is None and energy != 0:
                missing_prices += 1
                values["valuation_complete"] = False
            elif price is not None:
                values["value"] += energy * _number(price)

        monthly = []
        energy_total = _ZERO
        value_total = _ZERO
        production_complete = bool(months)
        valuation_complete = bool(months)
        for month, values in sorted(months.items()):
            energy_total += values["energy"]
            value_total += values["value"]
            production_complete &= values["production_complete"]
            valuation_complete &= values["valuation_complete"]
            average_price = (
                float(values["value"] / values["energy"])
                if values["valuation_complete"] and values["energy"]
                else None
            )
            monthly.append(
                {
                    "month": month,
                    "production_kwh": _rounded(values["energy"], _KWH)
                    if values["production_complete"]
                    else None,
                    "price_eur_per_kwh": average_price,
                    "value_eur": _rounded(values["value"], _CENT)
                    if values["valuation_complete"]
                    else None,
                    "production_complete": values["production_complete"],
                    "valuation_complete": values["valuation_complete"],
                }
            )
        wallet, wallet_complete = self._wallet(data.get("getBMSInjectionFromLastYear"))
        calendar_month = today.strftime("%Y-%m")
        return {
            "generated_at": self._now().astimezone(UTC).isoformat(),
            "last_measurement": last_measurement.isoformat()
            if last_measurement
            else None,
            "calendar_month": calendar_month,
            "monthly": monthly,
            "current_month": next(
                (m for m in monthly if m["month"] == calendar_month), None
            ),
            "latest_month": monthly[-1] if monthly else None,
            "current_price": current_price,
            "total": {
                "production_kwh": _rounded(energy_total, _KWH)
                if production_complete
                else None,
                "value_eur": _rounded(value_total, _CENT)
                if valuation_complete
                else None,
            },
            "wallet_eur": wallet,
            "data_quality": {
                "production_complete": production_complete,
                "valuation_complete": valuation_complete,
                "wallet_complete": wallet_complete,
                "missing_measurement_days": missing_measurements,
                "missing_price_days": missing_prices,
            },
        }

    @staticmethod
    def _wallet(data: Any) -> tuple[float | None, bool]:
        """Sum every eligible injection row; unknown schemas stay unavailable."""
        if not isinstance(data, dict) or data.get("consumptions") is None:
            return None, False
        periods = data["consumptions"]
        if not isinstance(periods, list):
            raise UrbanSolarApiError("Invalid wallet data from Urban Solar")
        total = _ZERO
        complete = True
        for period in periods:
            if not isinstance(period, dict):
                raise UrbanSolarApiError("Invalid wallet data from Urban Solar")
            rows = period.get("consumptions")
            if rows is None:
                complete = False
                continue
            if not isinstance(rows, list):
                raise UrbanSolarApiError("Invalid wallet data from Urban Solar")
            for row in rows:
                if not isinstance(row, dict):
                    raise UrbanSolarApiError("Invalid wallet data from Urban Solar")
                kind = row.get("type")
                if not isinstance(kind, str):
                    complete = False
                    continue
                if kind in _NON_INJECTION_TYPES:
                    continue
                if kind != "INJECTION" or row.get("notInvoicedVolume") is None:
                    complete = False
                    continue
                volume = _number(row["notInvoicedVolume"])
                if volume == 0:
                    continue
                if row.get("price") is None:
                    complete = False
                    continue
                total += volume * _number(row["price"])
        return (_rounded(total, _CENT), True) if complete else (None, False)

    @staticmethod
    def _price_for_day(pricing: list[dict[str, Any]], day: str) -> float | None:
        """Resolve a calendar day's price, rejecting ambiguous overlapping rates."""
        target = _day(day)
        matches: set[Decimal] = set()
        unknown = False
        for item in pricing:
            start = _day(item.get("startDate"))
            end = _day(item["endDate"]) if item.get("endDate") is not None else None
            if start <= target and (end is None or target <= end):
                if item.get("price") is None:
                    unknown = True
                else:
                    matches.add(_number(item["price"]))
        if len(matches) > 1:
            raise UrbanSolarApiError("Ambiguous pricing data from Urban Solar")
        return float(next(iter(matches))) if matches and not unknown else None
