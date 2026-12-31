"""Audit regressions tested against real HA/aiohttp classes without network."""

from __future__ import annotations

import base64
import json
import logging
from datetime import UTC, date, datetime
from pathlib import Path
from types import MappingProxyType
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

import aiohttp
import pytest
import voluptuous as vol
from aioresponses import aioresponses
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.util import dt as dt_util
from yarl import URL

from custom_components.urban_solar_energy.api import (
    API_URL,
    UrbanSolarApiError,
    UrbanSolarAuthenticationError,
    UrbanSolarClient,
)
from custom_components.urban_solar_energy.config_flow import ConfigFlow
from custom_components.urban_solar_energy.const import DOMAIN
from custom_components.urban_solar_energy.coordinator import (
    UrbanSolarDataUpdateCoordinator,
)
from custom_components.urban_solar_energy.diagnostics import (
    async_get_config_entry_diagnostics,
)
from custom_components.urban_solar_energy.sensor import (
    DESCRIPTIONS,
    UrbanSolarLastMeasurementSensor,
    UrbanSolarSensor,
)

NOW = datetime(2026, 12, 31, 12, tzinfo=UTC)
EMAIL = "private-audit@example.invalid"
PASSWORD = "private-password:/%é"
PDL = "01234567890123"
REMOTE_SECRET = "REMOTE_PRIVATE_DATA_DO_NOT_LOG"


def response_data() -> dict:
    """Two tariff periods in one month, each with 100 kWh injected."""
    return {
        "getInjectionIndexes": [
            {"d": "2026-12-01", "c": [{"c": "1", "v": 100000}]},
            {"d": "2026-12-20", "c": [{"c": "1", "v": 100000}]},
        ],
        "getBMSPricing": [
            {
                "startDate": "2026-12-01T00:00:00Z",
                "endDate": "2026-12-15T23:59:59Z",
                "price": 0.1,
            },
            {"startDate": "2026-12-16T00:00:00Z", "endDate": None, "price": 0.2},
        ],
        "getBMSInjectionFromLastYear": {"consumptions": []},
    }


def make_client(session=None, now=NOW) -> UrbanSolarClient:
    """Use a deterministic aware clock and synthetic private values."""
    return UrbanSolarClient(session, EMAIL, PASSWORD, PDL, now=lambda: now)


def make_entry() -> MagicMock:
    """Retain the upstream unique-ID contract while masking display labels."""
    entry = MagicMock(spec=ConfigEntry)
    entry.data = {"email": EMAIL, "password": PASSWORD, "pdl": PDL}
    entry.entry_id = "audit-entry"
    entry.unique_id = PDL
    entry.options = {}
    return entry


def assert_private_values_absent(text: str) -> None:
    """Cover both raw values and common Authorization representations."""
    for secret in (EMAIL, PASSWORD, PDL, REMOTE_SECRET):
        assert secret not in text
    assert base64.b64encode(f"{EMAIL}:{PASSWORD}".encode()).decode() not in text


@pytest.mark.parametrize("reverse", [False, True])
def test_daily_tariffs_are_order_independent(reverse):
    data = response_data()
    if reverse:
        data["getInjectionIndexes"].reverse()
        data["getBMSPricing"].reverse()
    result = make_client()._aggregate(data)
    assert result["total"] == {"production_kwh": 200.0, "value_eur": 30.0}
    assert result["current_month"]["price_eur_per_kwh"] == 0.15
    assert result["current_price"] == 0.2


def test_stale_data_never_becomes_the_current_month():
    fixture = json.loads(
        (Path(__file__).parent / "fixtures/urban_solar_response.json").read_text()
    )
    result = make_client()._aggregate(fixture["data"])
    assert result["current_month"] is None
    assert result["latest_month"]["month"] == "2025-03"
    assert result["current_price"] == 0.13
    assert result["last_measurement"] == "2025-03-20"
    assert result["generated_at"] == NOW.isoformat()


def test_local_calendar_at_a_utc_year_boundary():
    now = datetime(2027, 1, 1, 0, 30, tzinfo=UTC).astimezone(
        ZoneInfo("America/Los_Angeles")
    )
    result = make_client(now=now)._aggregate(response_data())
    assert result["calendar_month"] == "2026-12"
    assert result["current_month"]["month"] == "2026-12"


def test_rounding_is_applied_after_summing_all_months():
    data = response_data()
    data["getInjectionIndexes"] = [
        {"d": "2026-11-01", "c": [{"v": 40}]},
        {"d": "2026-12-01", "c": [{"v": 40}]},
    ]
    data["getBMSPricing"] = [{"startDate": "2026-01-01", "endDate": None, "price": 0.1}]
    result = make_client()._aggregate(data)
    assert [m["value_eur"] for m in result["monthly"]] == [0.0, 0.0]
    assert result["total"]["value_eur"] == 0.01


@pytest.mark.parametrize("missing", [None, []])
def test_unknown_counter_is_not_a_zero(missing):
    data = response_data()
    data["getInjectionIndexes"][0]["c"] = missing
    result = make_client()._aggregate(data)
    assert result["total"]["production_kwh"] is None
    assert result["total"]["value_eur"] is None
    assert result["data_quality"]["missing_measurement_days"] == 1


def test_missing_price_does_not_invent_zero_revenue():
    data = response_data()
    data["getBMSPricing"] = []
    result = make_client()._aggregate(data)
    assert result["total"]["production_kwh"] == 200.0
    assert result["total"]["value_eur"] is None
    assert result["data_quality"]["missing_price_days"] == 2


def test_known_zero_injection_does_not_require_a_price():
    data = response_data()
    data["getInjectionIndexes"] = [{"d": "2026-12-01", "c": [{"v": 0}]}]
    data["getBMSPricing"] = []
    result = make_client()._aggregate(data)
    assert result["total"] == {"production_kwh": 0.0, "value_eur": 0.0}


@pytest.mark.parametrize(
    "value", [float("nan"), float("inf"), "NaN", True, "invalid", -1]
)
def test_invalid_measurements_fail_safely(value):
    data = response_data()
    data["getInjectionIndexes"][0]["c"][0]["v"] = value
    with pytest.raises(UrbanSolarApiError):
        make_client()._aggregate(data)


@pytest.mark.parametrize(
    "field,value",
    [
        ("getInjectionIndexes", None),
        ("getInjectionIndexes", {}),
        ("getBMSPricing", None),
        ("getBMSPricing", ["invalid"]),
    ],
)
def test_invalid_response_schema_is_rejected(field, value):
    data = response_data()
    data[field] = value
    with pytest.raises(UrbanSolarApiError):
        make_client()._aggregate(data)


def test_ambiguous_prices_are_not_chosen_by_response_order():
    data = response_data()
    data["getBMSPricing"][0]["endDate"] = None
    with pytest.raises(UrbanSolarApiError, match="Ambiguous pricing"):
        make_client()._aggregate(data)


def test_future_measurements_do_not_claim_freshness():
    data = response_data()
    data["getInjectionIndexes"][0]["d"] = "2027-01-01"
    with pytest.raises(UrbanSolarApiError):
        make_client()._aggregate(data)


def test_empty_readings_do_not_claim_a_recent_measurement():
    data = response_data()
    data["getInjectionIndexes"] = [{"d": "2026-12-31", "c": [{"v": None}]}]
    result = make_client()._aggregate(data)
    assert result["last_measurement"] is None
    assert result["total"]["production_kwh"] is None


def test_wallet_sums_every_injection_and_excludes_consumption():
    data = response_data()
    data["getBMSInjectionFromLastYear"]["consumptions"] = [
        {
            "consumptions": [
                {"type": "INJECTION", "notInvoicedVolume": 50, "price": 0.1},
                {"type": "INJECTION", "notInvoicedVolume": 30, "price": 0.2},
                {"type": "CONSUMPTION", "notInvoicedVolume": 1000, "price": 0.5},
                {"type": "INJECTION", "notInvoicedVolume": 1, "price": 0},
            ]
        }
    ]
    result = make_client()._aggregate(data)
    assert result["wallet_eur"] == 11.0
    assert result["data_quality"]["wallet_complete"] is True


@pytest.mark.parametrize(
    "row",
    [
        {"type": "UNKNOWN", "notInvoicedVolume": 10, "price": 0.1},
        {"type": "INJECTION", "notInvoicedVolume": None, "price": 0.1},
        {"type": "INJECTION", "notInvoicedVolume": 10, "price": None},
        {"notInvoicedVolume": 10, "price": 0.1},
        {"type": [], "notInvoicedVolume": 10, "price": 0.1},
    ],
)
def test_unrecognized_wallet_data_is_unknown(row):
    data = response_data()
    data["getBMSInjectionFromLastYear"]["consumptions"] = [{"consumptions": [row]}]
    result = make_client()._aggregate(data)
    assert result["wallet_eur"] is None
    assert result["data_quality"]["wallet_complete"] is False


def test_negative_prices_and_exact_cent_rounding():
    data = response_data()
    data["getBMSInjectionFromLastYear"]["consumptions"] = [
        {
            "consumptions": [
                {"type": "INJECTION", "notInvoicedVolume": 1, "price": -0.005},
            ]
        }
    ]
    assert make_client()._aggregate(data)["wallet_eur"] == -0.01


@pytest.mark.asyncio
async def test_real_aiohttp_success_has_no_sensitive_logs(caplog):
    caplog.set_level(logging.DEBUG, logger="custom_components.urban_solar_energy")
    async with aiohttp.ClientSession() as session:
        with aioresponses() as mocked:
            mocked.post(API_URL + "/login", status=200)
            mocked.post(API_URL + "/graphql", payload={"data": response_data()})
            result = await make_client(session).async_fetch()
            calls = [call for requests in mocked.requests.values() for call in requests]
    assert result["total"]["value_eur"] == 30
    assert len(calls) == 2
    assert "Authorization" in calls[0].kwargs["headers"]
    assert "Authorization" not in calls[1].kwargs["headers"]
    assert all(call.kwargs["allow_redirects"] is False for call in calls)
    assert json.loads(calls[0].kwargs["data"]) == {"rememberMe": False}
    assert_private_values_absent(caplog.text)


@pytest.mark.asyncio
@pytest.mark.parametrize("endpoint", ["login", "graphql"])
@pytest.mark.parametrize("status", [301, 302, 307, 308, 429, 500])
async def test_redirects_and_http_errors_are_not_followed(endpoint, status, caplog):
    caplog.set_level(logging.DEBUG)
    async with aiohttp.ClientSession() as session:
        with aioresponses() as mocked:
            if endpoint == "graphql":
                mocked.post(API_URL + "/login", status=200)
            mocked.post(
                API_URL + "/" + endpoint,
                status=status,
                headers={"Location": "https://example.invalid/" + REMOTE_SECRET},
                body=REMOTE_SECRET,
            )
            with pytest.raises(UrbanSolarApiError) as error:
                await make_client(session).async_fetch()
    assert_private_values_absent(str(error.value) + caplog.text)


@pytest.mark.asyncio
@pytest.mark.parametrize("code", ["UNAUTHENTICATED", "UNAUTHORIZED", "FORBIDDEN"])
async def test_graphql_authentication_errors_start_reauthentication(code, caplog):
    async with aiohttp.ClientSession() as session:
        with aioresponses() as mocked:
            mocked.post(API_URL + "/login", status=200)
            mocked.post(
                API_URL + "/graphql",
                payload={
                    "errors": [
                        {"message": REMOTE_SECRET, "extensions": {"code": code}},
                    ]
                },
            )
            with pytest.raises(UrbanSolarAuthenticationError) as error:
                await make_client(session).async_fetch()
    assert_private_values_absent(str(error.value) + caplog.text)


@pytest.mark.asyncio
@pytest.mark.parametrize("error_type", [aiohttp.ClientError, TimeoutError])
async def test_transport_exceptions_are_sanitized(error_type, caplog):
    async with aiohttp.ClientSession() as session:
        with aioresponses() as mocked:
            mocked.post(API_URL + "/login", exception=error_type(REMOTE_SECRET))
            with pytest.raises(UrbanSolarApiError) as error:
                await make_client(session).async_fetch()
    assert error.value.__suppress_context__ is True
    assert_private_values_absent(str(error.value) + caplog.text)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "body",
    [
        REMOTE_SECRET,
        "[]",
        '{"errors": "PRIVATE_SERVER_RESPONSE"}',
        '{"data": null}',
        '{"errors":[{"message":"PRIVATE_SERVER_RESPONSE","extensions":{"code":[]}}]}',
    ],
)
async def test_malformed_cloud_responses_never_echo_body(body, caplog):
    async with aiohttp.ClientSession() as session:
        with aioresponses() as mocked:
            mocked.post(API_URL + "/login", status=200)
            mocked.post(API_URL + "/graphql", body=body)
            with pytest.raises(UrbanSolarApiError) as error:
                await make_client(session).async_fetch()
    assert_private_values_absent(str(error.value) + caplog.text)
    assert "PRIVATE_SERVER_RESPONSE" not in str(error.value) + caplog.text


@pytest.mark.asyncio
async def test_configuration_error_logs_and_password_defaults_are_safe(caplog):
    caplog.set_level(logging.DEBUG)
    flow = ConfigFlow()
    flow.hass = MagicMock(spec=HomeAssistant)
    with patch.object(
        flow,
        "_async_validate_input",
        AsyncMock(side_effect=RuntimeError(REMOTE_SECRET)),
    ):
        result = await flow.async_step_user(make_entry().data)
    assert result["errors"] == {"base": "unknown"}
    password_marker = next(
        key for key in result["data_schema"].schema if key.schema == "password"
    )
    assert password_marker.default is vol.UNDEFINED
    assert_private_values_absent(caplog.text)


@pytest.mark.asyncio
async def test_real_coordinator_preserves_data_and_counts_every_failure(
    tmp_path, caplog
):
    hass = HomeAssistant(str(tmp_path))
    entry = ConfigEntry(
        version=1,
        minor_version=1,
        domain=DOMAIN,
        title="Urban Solar",
        data=make_entry().data,
        options={},
        source="user",
        unique_id=PDL,
        discovery_keys=MappingProxyType({}),
        subentries_data=None,
    )
    client = make_client()
    good = client._aggregate(response_data())
    client.async_fetch = AsyncMock(
        side_effect=[
            good,
            UrbanSolarApiError(REMOTE_SECRET),
            RuntimeError(REMOTE_SECRET),
        ]
    )
    coordinator = UrbanSolarDataUpdateCoordinator(hass, entry, client)
    try:
        await coordinator.async_refresh()
        assert coordinator.last_update_success is True
        for failures in (1, 2):
            await coordinator.async_refresh()
            await hass.async_block_till_done()
            assert coordinator.consecutive_failures == failures
            assert coordinator.last_update_success is False
            assert coordinator.data == good
        assert_private_values_absent(caplog.text)
    finally:
        await hass.async_stop()


@pytest.mark.asyncio
async def test_real_ha_sessions_keep_account_cookies_separate(tmp_path):
    hass = HomeAssistant(str(tmp_path))
    first = second = None
    try:
        # A standalone HA test object has no network/zeroconf bootstrap.
        # Substitute only DNS discovery; no resolution or connection is performed.
        with patch(
            "homeassistant.helpers.aiohttp_client._async_make_resolver",
            return_value=aiohttp.resolver.ThreadedResolver(),
        ):
            first = async_create_clientsession(hass, auto_cleanup=False)
            second = async_create_clientsession(hass, auto_cleanup=False)
        first.cookie_jar.update_cookies(
            {"session": REMOTE_SECRET}, response_url=URL(API_URL)
        )
        assert (
            first.cookie_jar.filter_cookies(URL(API_URL))["session"].value
            == REMOTE_SECRET
        )
        assert not second.cookie_jar.filter_cookies(URL(API_URL))
    finally:
        if first is not None:
            first.detach()
        if second is not None:
            second.detach()
        await hass.async_stop()


def test_monthly_resets_are_explicit_in_ha_timezone(monkeypatch):
    zone = ZoneInfo("Europe/Paris")
    monkeypatch.setattr(dt_util, "DEFAULT_TIME_ZONE", zone)
    coordinator = MagicMock()
    description = next(d for d in DESCRIPTIONS if d.key == "current_month_production")
    sensor = UrbanSolarSensor(coordinator, make_entry(), description)
    coordinator.data = {"current_month": {"month": "2026-12", "production_kwh": 300}}
    assert sensor.last_reset == datetime(2026, 12, 1, tzinfo=zone)
    coordinator.data = {"current_month": {"month": "2027-01", "production_kwh": 5}}
    assert sensor.last_reset == datetime(2027, 1, 1, tzinfo=zone)
    coordinator.data = {"current_month": None}
    assert sensor.last_reset is None
    assert sensor.native_value is None


def test_reading_sensor_and_device_labels_do_not_expose_full_pdl():
    coordinator = MagicMock()
    coordinator.data = {"last_measurement": "2026-12-20"}
    sensor = UrbanSolarLastMeasurementSensor(coordinator, make_entry())
    assert sensor.native_value == date(2026, 12, 20)
    assert sensor.available is True
    assert PDL not in sensor.device_info.name
    assert sensor.unique_id == PDL + "_last_measurement"


@pytest.mark.asyncio
async def test_diagnostics_use_an_explicit_nonsensitive_allowlist():
    coordinator = MagicMock()
    coordinator.data = make_client()._aggregate(response_data())
    coordinator.data.update({"email": EMAIL, "password": PASSWORD, "pdl": PDL})
    coordinator.data["data_quality"]["surprise"] = REMOTE_SECRET
    coordinator.last_update_success = True
    coordinator.consecutive_failures = 0
    hass = MagicMock()
    hass.data = {DOMAIN: {"audit-entry": coordinator}}
    data = await async_get_config_entry_diagnostics(hass, make_entry())
    assert data["loaded"] is True
    assert_private_values_absent(json.dumps(data))
    assert "wallet_eur" not in data


@pytest.mark.asyncio
async def test_diagnostics_handle_unloaded_integration():
    hass = MagicMock()
    hass.data = {}
    assert await async_get_config_entry_diagnostics(hass, make_entry()) == {
        "loaded": False
    }
