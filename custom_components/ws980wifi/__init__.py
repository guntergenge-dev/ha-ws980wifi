"""Integration fuer die Wetterstation ELV WS980WiFi."""

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import WS980ConfigEntry, WS980Coordinator

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: WS980ConfigEntry) -> bool:
    """Station einrichten."""
    coordinator = WS980Coordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WS980ConfigEntry) -> bool:
    """Station entfernen."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
