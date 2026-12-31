"""Minimal support diagnostics: no config, PDL, credentials, or financial data."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Export only retrieval health instead of raw provider or config data."""
    coordinator = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if coordinator is None:
        return {"loaded": False}
    data = coordinator.data or {}
    # Explicit allowlist; never copy data_quality or config dictionaries wholesale.
    quality = data.get("data_quality", {})
    return {
        "loaded": True,
        "last_update_success": coordinator.last_update_success,
        "consecutive_failures": coordinator.consecutive_failures,
        "last_retrieval": data.get("generated_at"),
        "last_measurement": data.get("last_measurement"),
        "production_complete": quality.get("production_complete"),
        "valuation_complete": quality.get("valuation_complete"),
        "wallet_complete": quality.get("wallet_complete"),
    }
