"""Regelmaessige Abfrage der Wetterstation."""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, UPDATE_INTERVAL
from .protocol import WS980Error, fetch

_LOGGER = logging.getLogger(__name__)

type WS980ConfigEntry = ConfigEntry[WS980Coordinator]


class WS980Coordinator(DataUpdateCoordinator[dict[str, float | int | None]]):
    """Holt alle Messwerte mit einer Abfrage."""

    config_entry: WS980ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: WS980ConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=UPDATE_INTERVAL,
        )

    async def _async_update_data(self) -> dict[str, float | int | None]:
        data = self.config_entry.data
        try:
            return await fetch(data[CONF_HOST], data[CONF_PORT])
        except WS980Error as err:
            raise UpdateFailed(str(err)) from err
