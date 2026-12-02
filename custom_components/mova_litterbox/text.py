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
from .schedule import SCHEDULE_DEFINITIONS, ScheduleDefinition, schedule_value_error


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
    entities.extend(
        MovaScheduleRawText(coordinator, did, definition)
        for definition in SCHEDULE_DEFINITIONS
    )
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


class MovaScheduleRawText(MovaUnknownPropertyText):
    _attr_icon = "mdi:calendar-clock"

    def __init__(
        self,
        coordinator: MovaLitterboxCoordinator,
        did: str,
        definition: ScheduleDefinition,
    ) -> None:
        super().__init__(
            coordinator, did, definition.siid, definition.piid
        )
        suffix = "_test" if definition.experimental else ""
        test_label = " Test" if definition.experimental else ""
        self._attr_unique_id = f"{did}_{definition.key}_raw_hex{suffix}"
        self._attr_name = f"{definition.name} Raw Hex{test_label}"

    async def async_set_value(self, value: str) -> None:
        error = schedule_value_error(value)
        if error is not None:
            raise HomeAssistantError(f"Invalid schedule: {error}")
        await super().async_set_value(value)
