import voluptuous as vol
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er

from .api import MovaApiError, MovaAuthError
from .const import DOMAIN
from .coordinator import MovaLitterboxCoordinator

SERVICE_SEND_MIOT_ACTION = "send_miot_action"
SERVICE_SCHEMA = vol.Schema(
    {
        vol.Required("entity_id"): cv.entity_id,
        vol.Required("siid"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Required("aiid"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("arguments", default=[]): list,
        vol.Required("confirm"): bool,
    }
)


async def async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_SEND_MIOT_ACTION):
        return

    async def async_send_miot_action(call: ServiceCall) -> None:
        if not call.data["confirm"]:
            raise HomeAssistantError(
                "Set confirm: true to explicitly send an experimental device action"
            )
        if call.context.user_id is None:
            raise HomeAssistantError(
                "Experimental actions must be called manually from Home Assistant"
            )

        registry_entry = er.async_get(hass).async_get(call.data["entity_id"])
        if (
            registry_entry is None
            or registry_entry.platform != DOMAIN
            or registry_entry.config_entry_id is None
        ):
            raise HomeAssistantError(
                "entity_id must belong to a configured MOVA Litter Box"
            )
        config_entry = hass.config_entries.async_get_entry(
            registry_entry.config_entry_id
        )
        if config_entry is None or not isinstance(
            config_entry.runtime_data, MovaLitterboxCoordinator
        ):
            raise HomeAssistantError("The selected MOVA device is not loaded")

        try:
            await config_entry.runtime_data.async_run_miot_action(
                call.data["siid"],
                call.data["aiid"],
                call.data["arguments"],
            )
        except MovaAuthError as err:
            raise HomeAssistantError(
                f"Authentication failed while sending the experimental action: {err}"
            ) from err
        except MovaApiError as err:
            raise HomeAssistantError(
                f"The MOVA API rejected the experimental action: {err}"
            ) from err

    hass.services.async_register(
        DOMAIN,
        SERVICE_SEND_MIOT_ACTION,
        async_send_miot_action,
        schema=SERVICE_SCHEMA,
    )


def async_remove_services_if_unused(
    hass: HomeAssistant, unloading_entry_id: str
) -> None:
    another_entry_loaded = any(
        entry.entry_id != unloading_entry_id
        and entry.state is ConfigEntryState.LOADED
        for entry in hass.config_entries.async_entries(DOMAIN)
    )
    if not another_entry_loaded and hass.services.has_service(
        DOMAIN, SERVICE_SEND_MIOT_ACTION
    ):
        hass.services.async_remove(DOMAIN, SERVICE_SEND_MIOT_ACTION)
