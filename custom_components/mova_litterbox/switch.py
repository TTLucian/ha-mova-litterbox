from dataclasses import replace
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import MovaApiError, MovaAuthError
from .const import (
    CONF_DID,
    EXPERIMENTAL_SWITCH_PROPERTIES,
    PROPERTY_DEFINITIONS,
    SWITCH_ICONS,
    SWITCH_PROPERTIES,
)
from .coordinator import MovaLitterboxCoordinator
from .entity import MovaBaseEntity
from .schedule import SCHEDULE_DEFINITIONS, ScheduleDefinition
from .schedule_entity import MovaScheduleEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    del hass
    coordinator: MovaLitterboxCoordinator = entry.runtime_data
    did = entry.data[CONF_DID]

    entities: list[SwitchEntity] = [
        MovaSettingSwitch(coordinator, did, siid, piid)
        for siid, piid in SWITCH_PROPERTIES
    ]
    entities.extend(
        MovaSettingSwitch(coordinator, did, siid, piid, test_control=True)
        for siid, piid in EXPERIMENTAL_SWITCH_PROPERTIES
    )
    entities.extend(
        MovaScheduleEnabledSwitch(coordinator, did, definition)
        for definition in SCHEDULE_DEFINITIONS
    )
    async_add_entities(entities)


class MovaSettingSwitch(MovaBaseEntity, SwitchEntity):
    def __init__(
        self,
        coordinator: MovaLitterboxCoordinator,
        did: str,
        siid: int,
        piid: int,
        *,
        test_control: bool = False,
    ) -> None:
        prop_def = PROPERTY_DEFINITIONS[(siid, piid)]
        key, name, _ = prop_def
        if test_control:
            key = f"{key}_test"
            name = f"{name} Test"
        super().__init__(coordinator, did, key, name)
        self._siid = siid
        self._piid = piid
        self._attr_icon = SWITCH_ICONS.get((siid, piid))

    @property
    def is_on(self) -> bool | None:
        props = self.coordinator.data.get("properties", {})
        value = props.get((self._siid, self._piid))
        if value is None:
            return None
        return bool(value)

    async def async_turn_on(self, **kwargs: Any) -> None:
        del kwargs
        try:
            await self.coordinator.async_set_property(self._siid, self._piid, 1)
        except MovaAuthError as err:
            raise HomeAssistantError(f"Authentication failed while turning on {self.name}: {err}") from err
        except MovaApiError as err:
            raise HomeAssistantError(f"Failed to turn on {self.name}: {err}") from err

    async def async_turn_off(self, **kwargs: Any) -> None:
        del kwargs
        try:
            await self.coordinator.async_set_property(self._siid, self._piid, 0)
        except MovaAuthError as err:
            raise HomeAssistantError(f"Authentication failed while turning off {self.name}: {err}") from err
        except MovaApiError as err:
            raise HomeAssistantError(f"Failed to turn off {self.name}: {err}") from err


class MovaScheduleEnabledSwitch(MovaScheduleEntity, SwitchEntity):
    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:calendar-clock"

    def __init__(
        self,
        coordinator: MovaLitterboxCoordinator,
        did: str,
        definition: ScheduleDefinition,
    ) -> None:
        super().__init__(
            coordinator,
            did,
            definition,
            f"{definition.key}_enabled",
            f"{definition.name} Interval Enabled",
        )

    @property
    def is_on(self) -> bool | None:
        interval = self._selected_interval()
        return interval.enabled if interval is not None else None

    async def async_turn_on(self, **kwargs: Any) -> None:
        del kwargs
        interval = self._selected_interval()
        if interval is None:
            raise HomeAssistantError(
                f"No interval is available for {self._schedule_definition.name}"
            )
        await self._write_selected_interval(replace(interval, enabled=True))

    async def async_turn_off(self, **kwargs: Any) -> None:
        del kwargs
        interval = self._selected_interval()
        if interval is None:
            raise HomeAssistantError(
                f"No interval is available for {self._schedule_definition.name}"
            )
        await self._write_selected_interval(replace(interval, enabled=False))
