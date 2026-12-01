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
    async_add_entities(
        [
            MovaUnknownPropertyText(coordinator, did, siid, piid)
            for siid, piid in EXPERIMENTAL_TEXT_PROPERTIES
        ]
    )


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
            await self.coordinator.client.set_property(self._siid, self._piid, value)
        except MovaAuthError as err:
            raise HomeAssistantError(
                f"Authentication failed while testing property "
                f"{self._siid}.{self._piid}: {err}"
            ) from err
        except MovaApiError as err:
            raise HomeAssistantError(
                f"Failed to test property {self._siid}.{self._piid}: {err}"
            ) from err
        await self.coordinator.async_request_refresh()
