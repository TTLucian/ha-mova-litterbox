from homeassistant.components.text import TextEntity, TextMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import MovaApiError, MovaAuthError
from .const import CONF_DID, EXPERIMENTAL_TEXT_PROPERTIES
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
    entities = [
        MovaUnknownPropertyText(coordinator, did, siid, piid)
        for siid, piid in EXPERIMENTAL_TEXT_PROPERTIES
    ]
    entities.append(MovaDndScheduleTestText(coordinator, did))
    async_add_entities(entities)


class MovaUnknownPropertyText(MovaBaseEntity, TextEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:text-box-edit-outline"
    _attr_mode = TextMode.TEXT
    _attr_native_min = 0
    _attr_native_max = 255

    def __init__(
        self, coordinator: MovaLitterboxCoordinator, did: str, siid: int, piid: int
    ) -> None:
        super().__init__(
            coordinator,
            did,
            f"unknown_property_{siid}_{piid}_text_test",
            f"Unknown Property {siid}.{piid} Test Value",
        )
        self._siid = siid
        self._piid = piid

    @property
    def native_value(self) -> str | None:
        value = self.coordinator.data.get("properties", {}).get(
            (self._siid, self._piid)
        )
        if value is None:
            return None
        return str(value)

    async def async_set_value(self, value: str) -> None:
        try:
            await self.coordinator.async_set_property(self._siid, self._piid, value)
        except MovaAuthError as err:
            raise HomeAssistantError(
                f"Authentication failed while testing property "
                f"{self._siid}.{self._piid}: {err}"
            ) from err
        except MovaApiError as err:
            raise HomeAssistantError(
                f"Failed to test property {self._siid}.{self._piid}: {err}"
            ) from err


class MovaDndScheduleTestText(MovaUnknownPropertyText):
    _attr_icon = "mdi:calendar-clock"

    def __init__(self, coordinator: MovaLitterboxCoordinator, did: str) -> None:
        super().__init__(coordinator, did, 3, 6)
        self._attr_unique_id = f"{did}_dnd_schedule_test"
        self._attr_name = "DND Schedule Test"

    async def async_set_value(self, value: str) -> None:
        error = _schedule_value_error(value)
        if error is not None:
            raise HomeAssistantError(f"Invalid DND schedule: {error}")
        await super().async_set_value(value)


def _schedule_value_error(value: str) -> str | None:
    if not value:
        return "enter at least one five-byte interval"
    if len(value) % 10:
        return "hex string must contain complete five-byte intervals"
    if any(character not in "0123456789abcdefABCDEF" for character in value):
        return "value must contain only hexadecimal characters"

    for offset in range(0, len(value), 10):
        slot = value[offset : offset + 10]
        enabled_flag = slot[0:2].upper()
        if enabled_flag not in {"FF", "7F"}:
            return f"interval {offset // 10 + 1} must start with FF or 7F"
        start_hour, start_minute, end_hour, end_minute = (
            int(slot[index : index + 2], 16) for index in (2, 4, 6, 8)
        )
        if start_hour > 23 or end_hour > 23:
            return f"interval {offset // 10 + 1} hours must be between 00 and 23"
        if start_minute > 59 or end_minute > 59:
            return f"interval {offset // 10 + 1} minutes must be between 00 and 59"
    return None
