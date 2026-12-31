"""Data update coordinator for Urban Solar.

This module provides the UrbanSolarDataUpdateCoordinator class, which manages
periodic data updates from the Urban Solar API and caches the results for
all sensor entities to use.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import UrbanSolarApiError, UrbanSolarAuthenticationError, UrbanSolarClient
from .const import (
    CONF_SCAN_INTERVAL_HOURS,
    DEFAULT_SCAN_INTERVAL_HOURS,
    DOMAIN,
    MAX_SCAN_INTERVAL_HOURS,
    MIN_SCAN_INTERVAL_HOURS,
)

# Logger for coordinator operations
_LOGGER = logging.getLogger(__name__)


class UrbanSolarDataUpdateCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator for fetching and caching Urban Solar data.

    This class extends Home Assistant's DataUpdateCoordinator to:
    - Periodically fetch data from the Urban Solar API.
    - Cache the data for all sensor entities to use.
    - Handle errors (e.g., authentication failures, API timeouts).

    Attributes:
        client: UrbanSolarClient instance for making API requests.
    """

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, client: UrbanSolarClient
    ) -> None:
        """Initialize the coordinator.

        Args:
            hass: Home Assistant core instance.
            entry: Configuration entry for this integration.
            client: UrbanSolarClient instance for API requests.
        """
        entry_options = getattr(entry, "options", {})
        options = entry_options if isinstance(entry_options, Mapping) else {}
        scan_interval_hours = options.get(
            CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS
        )
        try:
            scan_interval_hours = int(scan_interval_hours)
        except TypeError, ValueError:
            scan_interval_hours = DEFAULT_SCAN_INTERVAL_HOURS
        scan_interval_hours = max(
            MIN_SCAN_INTERVAL_HOURS,
            min(MAX_SCAN_INTERVAL_HOURS, scan_interval_hours),
        )

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(hours=scan_interval_hours),
            always_update=False,
        )
        self.client = client
        # Number of consecutive failed refreshes, exposed by the status sensor.
        self.consecutive_failures = 0

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch and return the latest data from Urban Solar API.

        This method is called automatically by the coordinator at the specified
        update interval (default: every 24 hours, configurable in options).

        Returns:
            dict: Aggregated data from the Urban Solar API (see api._aggregate for structure).

        Raises:
            ConfigEntryAuthFailed: If authentication fails (triggers re-authentication flow).
            UpdateFailed: If there is an API error or other issue.
        """
        _LOGGER.debug("Starting _async_update_data for coordinator")
        try:
            data = await self.client.async_fetch()
            self.consecutive_failures = 0
            _LOGGER.debug("Urban Solar refresh succeeded")
            return data
        except UrbanSolarAuthenticationError:
            self.consecutive_failures += 1
            self.hass.loop.call_soon(self.async_update_listeners)
            _LOGGER.error("Urban Solar authentication required")
            # Raise ConfigEntryAuthFailed to trigger Home Assistant's re-authentication flow
            raise ConfigEntryAuthFailed("Urban Solar authentication required") from None
        except UrbanSolarApiError:
            self.consecutive_failures += 1
            self.hass.loop.call_soon(self.async_update_listeners)
            _LOGGER.error("Urban Solar refresh failed")
            raise UpdateFailed("Urban Solar refresh failed") from None
        except Exception:  # noqa: BLE001 -- keep remote data out of logs and HA errors
            self.consecutive_failures += 1
            self.hass.loop.call_soon(self.async_update_listeners)
            _LOGGER.error("Unexpected Urban Solar refresh error")
            raise UpdateFailed("Unexpected Urban Solar refresh error") from None
