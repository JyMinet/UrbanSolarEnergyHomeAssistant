"""Constants for the Urban Solar integration.

This module defines constants used across the Urban Solar Home Assistant integration,
including configuration keys and update intervals.
"""

from datetime import timedelta

from homeassistant.const import CONF_EMAIL as CONF_EMAIL
from homeassistant.const import CONF_PASSWORD as CONF_PASSWORD

# Domain name for this integration (used in entity IDs, service names, etc.)
DOMAIN = "urban_solar_energy"

# Configuration entry keys
CONF_PDL = "pdl"  # Point of Delivery (PDL) identifier

# Scan interval options (expressed in hours)
CONF_SCAN_INTERVAL_HOURS = "scan_interval_hours"
DEFAULT_SCAN_INTERVAL_HOURS = 24
MIN_SCAN_INTERVAL_HOURS = 1
MAX_SCAN_INTERVAL_HOURS = 168

# Default refresh interval, kept for compatibility with existing callers
UPDATE_INTERVAL = timedelta(hours=DEFAULT_SCAN_INTERVAL_HOURS)


def device_name(pdl: str) -> str:
    """Use a partial reference for display, keeping existing registry IDs stable."""
    return f"Urban Solar ••••{pdl[-4:]}" if len(pdl) >= 4 else "Urban Solar"
