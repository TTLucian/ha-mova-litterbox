import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import MovaApiError, MovaAuthError
from .const import CLEANING_MODES, CONF_DID
from .coordinator import MovaLitterboxCoordinator
from .entity import MovaBaseEntity

_LOGGER = logging.getLogger(__name__)

CLEANING_MODE_VALUE_TO_LABEL = CLEANING_MODES
CLEANING_MODE_LABEL_TO_VALUE = {v: k for k, v in CLEANING_MODES.items()}
AIR_PURIFICATION_MODES = {
    "Quick": 6,
    "Standard": 18,
    "Long": 36,
}
AIR_PURIFICATION_MODE_VALUE_TO_LABEL = {
    value: label for label, value in AIR_PURIFICATION_MODES.items()
}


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
            MovaCleaningModeSelect(coordinator, did),
            MovaAirPurificationModeTestSelect(coordinator, did),
        ]
    )


class MovaCleaningModeSelect(MovaBaseEntity, SelectEntity):
    _attr_icon = "mdi:broom"

    def __init__(
        self,
        coordinator: MovaLitterboxCoordinator,
        did: str,
    ) -> None:
        super().__init__(coordinator, did, "cleaning_mode", "Cleaning Mode")
        self._attr_options = list(CLEANING_MODES.values())

    @property
    def current_option(self) -> str | None:
        props = self.coordinator.data.get("properties", {})
        value = props.get((3, 1))
        if value is None:
            return None
        return CLEANING_MODE_VALUE_TO_LABEL.get(value)

    async def async_select_option(self, option: str) -> None:
        value = CLEANING_MODE_LABEL_TO_VALUE.get(option)
        if value is None:
            _LOGGER.warning("Unknown cleaning mode option: %s", option)
            return
        try:
            await self.coordinator.async_set_property(3, 1, value)
        except MovaAuthError as err:
            raise HomeAssistantError(f"Authentication failed while setting cleaning mode: {err}") from err
        except MovaApiError as err:
            raise HomeAssistantError(f"Failed to set cleaning mode: {err}") from err


class MovaAirPurificationModeTestSelect(MovaBaseEntity, SelectEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:air-purifier"

    def __init__(
        self,
        coordinator: MovaLitterboxCoordinator,
        did: str,
    ) -> None:
        super().__init__(
            coordinator,
            did,
            "air_purification_mode_test",
            "Air Purification Mode Test",
        )
        self._attr_options = list(AIR_PURIFICATION_MODES)

    @property
    def current_option(self) -> str | None:
        properties = self.coordinator.data.get("properties", {})
        value = properties.get((3, 17))
        return AIR_PURIFICATION_MODE_VALUE_TO_LABEL.get(value)

    async def async_select_option(self, option: str) -> None:
        value = AIR_PURIFICATION_MODES.get(option)
        if value is None:
            raise HomeAssistantError(
                f"Unsupported air purification mode option: {option}"
            )
        try:
            await self.coordinator.async_set_property(3, 17, value)
        except MovaAuthError as err:
            raise HomeAssistantError(
                f"Authentication failed while testing air purification mode: {err}"
            ) from err
        except MovaApiError as err:
            raise HomeAssistantError(
                f"Failed to test air purification mode: {err}"
            ) from err
