from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import MovaApiError, MovaAuthError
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
            MovaManualCleanAirPurificationButton(coordinator, did),
            MovaManualDeodorizingButton(coordinator, did),
        ]
    )


class MovaMomentaryPropertyButton(MovaBaseEntity, ButtonEntity):
    def __init__(
        self,
        coordinator: MovaLitterboxCoordinator,
        did: str,
        key: str,
        name: str,
        siid: int,
        piid: int,
        icon: str,
    ) -> None:
        super().__init__(coordinator, did, key, name)
        self._siid = siid
        self._piid = piid
        self._attr_icon = icon

    @property
    def available(self) -> bool:
        return super().available and not self.coordinator.device_action_in_progress

    async def async_press(self) -> None:
        try:
            await self.coordinator.async_run_momentary_property_action(
                self._siid, self._piid
            )
        except MovaAuthError as err:
            raise HomeAssistantError(
                f"Authentication failed while starting {self.name}: {err}"
            ) from err
        except MovaApiError as err:
            raise HomeAssistantError(f"Failed to start {self.name}: {err}") from err


class MovaManualCleanAirPurificationButton(MovaMomentaryPropertyButton):
    def __init__(self, coordinator: MovaLitterboxCoordinator, did: str) -> None:
        super().__init__(
            coordinator,
            did,
            "manual_clean_air_purification",
            "Manual Clean / Air Purification",
            3,
            13,
            "mdi:air-purifier",
        )


class MovaManualDeodorizingButton(MovaMomentaryPropertyButton):
    def __init__(self, coordinator: MovaLitterboxCoordinator, did: str) -> None:
        super().__init__(
            coordinator,
            did,
            "manual_deodorizing",
            "Manual Deodorizing",
            3,
            14,
            "mdi:spray",
        )
