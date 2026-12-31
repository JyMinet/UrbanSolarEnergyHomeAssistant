"""Defensive backend checks with normal data; no exploit or global patches."""

from __future__ import annotations

import ast
import importlib
import json
from datetime import UTC, datetime
from importlib import metadata
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import aiohttp
import meteorjson
import orjson
import pytest
from awesomeversion import AwesomeVersion
from homeassistant.core import State
from homeassistant.helpers import json as ha_json
from homeassistant.helpers.aiohttp_client import HassClientResponse
from homeassistant.util import json as ha_util_json

from custom_components.urban_solar_energy.api import UrbanSolarClient

PROJECT = Path(__file__).parent.parent
COMPONENT = PROJECT / "custom_components/urban_solar_energy"


def test_installed_orjson_metadata_is_distinct_from_the_loaded_backend():
    """The inventory label alone must not be used as evidence of exposure."""
    assert metadata.version("orjson") == "3.13.0"
    assert metadata.version("meteorjson-orjson") == "0.1.0"
    assert orjson is meteorjson
    assert orjson.dumps.__module__ == "meteorjson"
    assert orjson.loads.__module__ == "meteorjson"


def test_legacy_native_import_also_resolves_to_meteorjson():
    """The official compatibility adapter covers the legacy native import."""
    assert importlib.import_module("orjson.orjson") is importlib.import_module(
        "meteorjson.meteorjson"
    )


def test_ha_serializers_are_bound_to_the_corrected_backend():
    """Check actual bound functions, including HA's cached partials."""
    assert ha_json.json_bytes.func is meteorjson.dumps
    assert ha_json.json_bytes_sorted.func is meteorjson.dumps
    assert ha_json.orjson is meteorjson


def test_ha_http_and_storage_decoder_use_the_corrected_backend():
    """A text import statement is insufficient: inspect the runtime binding."""
    assert ha_util_json.orjson is meteorjson
    assert HassClientResponse.json.__kwdefaults__["loads"] is ha_util_json.json_loads


def test_supported_ha_floor_contains_the_official_security_migration():
    """The candidate already excludes HA releases preceding the official fix."""
    floor = AwesomeVersion(
        json.loads((PROJECT / "hacs.json").read_text())["homeassistant"]
    )
    assert floor >= AwesomeVersion("2026.12.2")
    assert AwesomeVersion(metadata.version("homeassistant")) >= floor


def test_component_has_no_image_math_or_native_json_import_path():
    """The data-only component must not introduce the vulnerable image operation."""
    imported = []
    for path in COMPONENT.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                imported.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                imported.append(node.module)
    assert not any(
        module.split(".")[0] in {"PIL", "orjson", "meteorjson"} for module in imported
    )


def test_normal_sensor_state_serializes_with_the_corrected_ha_backend():
    """Verify ordinary HA state interoperability, without attack-shaped data."""
    assert ha_json.json_bytes.func is meteorjson.dumps
    state = State(
        "sensor.urban_solar_reference",
        "200",
        attributes={
            "monthly": [{"month": "2026-12", "production_kwh": 200.0}],
            "quality": {"complete": True},
        },
    )
    decoded = json.loads(ha_json.json_bytes({"state": state}))
    assert decoded["state"]["attributes"]["monthly"][0]["production_kwh"] == 200.0
    assert decoded["state"]["attributes"]["quality"]["complete"] is True


@pytest.mark.asyncio
async def test_portal_requests_and_response_keep_the_stdlib_json_boundary():
    """The portal cannot select or invoke a native JSON parser in this client."""
    data = json.loads(
        (PROJECT / "tests/fixtures/urban_solar_response.json").read_text()
    )
    response = MagicMock()
    response.status = 200
    response.json = AsyncMock(return_value=data)
    session = MagicMock(spec=aiohttp.ClientSession)
    session.post.return_value.__aenter__.return_value = response
    client = UrbanSolarClient(
        session,
        "synthetic@example.invalid",
        "SYNTHETIC_ONLY",
        "01234567890123",
        now=lambda: datetime(2026, 12, 31, tzinfo=UTC),
    )
    result = await client.async_fetch()
    response.json.assert_awaited_once_with(loads=json.loads)
    assert result["total"]["production_kwh"] == 78.5
    assert len(session.post.call_args_list) == 2
    for call in session.post.call_args_list:
        assert "json" not in call.kwargs
        assert isinstance(call.kwargs["data"], str)
        assert isinstance(json.loads(call.kwargs["data"]), dict)
