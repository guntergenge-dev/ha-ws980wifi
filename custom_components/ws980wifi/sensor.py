"""Sensoren der WS980WiFi."""

from __future__ import annotations

from homeassistant.components.sensor import (
    SensorDeviceClass as DC,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass as SC,
)
from homeassistant.const import (
    DEGREE,
    LIGHT_LUX,
    PERCENTAGE,
    UnitOfPrecipitationDepth,
    UnitOfPressure,
    UnitOfSpeed,
    UnitOfTemperature,
    UnitOfVolumetricFlux,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import WS980ConfigEntry, WS980Coordinator

PARALLEL_UPDATES = 0


def _sensor(key, unit, device_class, state_class=SC.MEASUREMENT, digits=1, icon=None):
    return SensorEntityDescription(
        key=key,
        translation_key=key,
        native_unit_of_measurement=unit,
        device_class=device_class,
        state_class=state_class,
        suggested_display_precision=digits,
        icon=icon,
    )


_C = UnitOfTemperature.CELSIUS
_MM = UnitOfPrecipitationDepth.MILLIMETERS
_MS = UnitOfSpeed.METERS_PER_SECOND

SENSORS = (
    _sensor("inside_temperature", _C, DC.TEMPERATURE),
    _sensor("outside_temperature", _C, DC.TEMPERATURE),
    _sensor("dew_point", _C, DC.TEMPERATURE),
    _sensor("wind_chill", _C, DC.TEMPERATURE),
    _sensor("heat_index", _C, DC.TEMPERATURE),
    _sensor("inside_humidity", PERCENTAGE, DC.HUMIDITY, digits=0),
    _sensor("outside_humidity", PERCENTAGE, DC.HUMIDITY, digits=0),
    _sensor("pressure_absolute", UnitOfPressure.HPA, DC.ATMOSPHERIC_PRESSURE),
    _sensor("pressure_relative", UnitOfPressure.HPA, DC.ATMOSPHERIC_PRESSURE),
    _sensor("wind_direction", DEGREE, DC.WIND_DIRECTION, SC.MEASUREMENT_ANGLE, 0),
    _sensor("wind_speed", _MS, DC.WIND_SPEED),
    _sensor("wind_gust", _MS, DC.WIND_SPEED),
    _sensor(
        "rain_rate",
        UnitOfVolumetricFlux.MILLIMETERS_PER_HOUR,
        DC.PRECIPITATION_INTENSITY,
    ),
    _sensor("rain_day", _MM, DC.PRECIPITATION, SC.TOTAL_INCREASING),
    _sensor("rain_week", _MM, DC.PRECIPITATION, SC.TOTAL_INCREASING),
    _sensor("rain_month", _MM, DC.PRECIPITATION, SC.TOTAL_INCREASING),
    _sensor("rain_year", _MM, DC.PRECIPITATION, SC.TOTAL_INCREASING),
    _sensor("rain_total", _MM, DC.PRECIPITATION, SC.TOTAL_INCREASING),
    _sensor("light", LIGHT_LUX, DC.ILLUMINANCE, digits=0),
    _sensor("uv_radiation", "µW/m²", None, icon="mdi:sun-wireless"),
    _sensor("uv_index", None, None, digits=0, icon="mdi:sun-wireless"),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: WS980ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Sensoren anlegen."""
    async_add_entities(
        WS980Sensor(entry.runtime_data, description) for description in SENSORS
    )


class WS980Sensor(CoordinatorEntity[WS980Coordinator], SensorEntity):
    """Ein Messwert der Station."""

    _attr_has_entity_name = True

    def __init__(
        self, coordinator: WS980Coordinator, description: SensorEntityDescription
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        entry_id = coordinator.config_entry.entry_id
        self._attr_unique_id = f"{entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name="WS980WiFi",
            manufacturer="ELV",
            model="WS980WiFi",
        )

    @property
    def native_value(self) -> float | int | None:
        """Letzter gueltiger Wert; 0 bleibt 0."""
        return self.coordinator.data[self.entity_description.key]
