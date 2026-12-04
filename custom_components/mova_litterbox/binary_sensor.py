from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_DID
from .coordinator import MovaLitterboxCoordinator
from .entity import MovaBaseEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    del hass
    coordinator: MovaLitterboxCoordinator = entry.runtime_data
    did = entry.data[CONF_DID]
    async_add_entities(
        [
            MovaMqttConnectionSensor(coordinator, did),
            MovaDeviceReachabilitySensor(coordinator, did),
        ]
    )


class MovaMqttConnectionSensor(MovaBaseEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: MovaLitterboxCoordinator, did: str
    ) -> None:
        super().__init__(
            coordinator, did, "mqtt_broker_connection", "MOVA MQTT Broker Connection"
        )
        self._attr_translation_key = "mqtt_broker_connection"

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.mqtt_connected

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        last_message = self.coordinator.mqtt_last_message
        if last_message is None:
            return {}
        return {"last_message_received": last_message.isoformat()}


class MovaDeviceReachabilitySensor(MovaBaseEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, coordinator: MovaLitterboxCoordinator, did: str
    ) -> None:
        super().__init__(
            coordinator, did, "device_reachability", "MOVA Device Reachability"
        )
        self._attr_translation_key = "device_reachability"

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.device_reachable

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        checked_at = self.coordinator.device_reachability_checked_at
        if checked_at is None:
            return {}
        return {"last_checked": checked_at.isoformat()}
