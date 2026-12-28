"""Button platform for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.entity_utils.filter_reminder import async_add_filter_reminder_entities
from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er

from .emergency_stop import ENTITY_DESCRIPTIONS as EMERGENCY_STOP_DESCRIPTIONS, AirfiActivateEmergencyStopButton
from .filter import ENTITY_DESCRIPTIONS as FILTER_DESCRIPTIONS, AirfiResetFilterReminderButton
from .release import ENTITY_DESCRIPTIONS as RELEASE_DESCRIPTIONS, AirfiReleaseEmergencyStopButton
from .stop import ENTITY_DESCRIPTIONS as STOP_DESCRIPTIONS, AirfiStopVentilationButton, accepts_stop

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: AirfiConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the button platform; most units on old firmware get no button that stops the fans."""
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        AirfiStopVentilationButton(coordinator, description)
        for description in STOP_DESCRIPTIONS
        if accepts_stop(coordinator) or _async_enabled_before(hass, entry, description.key)
    )
    _async_enable_release(hass, entry)
    async_add_entities(
        [
            *(
                AirfiActivateEmergencyStopButton(coordinator, description)
                for description in EMERGENCY_STOP_DESCRIPTIONS
            ),
            *(AirfiReleaseEmergencyStopButton(coordinator, description) for description in RELEASE_DESCRIPTIONS),
        ]
    )
    async_add_filter_reminder_entities(
        coordinator,
        async_add_entities,
        Platform.BUTTON,
        AirfiResetFilterReminderButton,
        FILTER_DESCRIPTIONS,
    )


@callback
def _async_registered(hass: HomeAssistant, entry: AirfiConfigEntry, key: str) -> er.RegistryEntry | None:
    """Return the registry entry of this unit's button, or None before it is first added."""
    entity_registry = er.async_get(hass)
    entity_id = entity_registry.async_get_entity_id(Platform.BUTTON, DOMAIN, f"{entry.unique_id}_{key}")
    return entity_registry.async_get(entity_id) if entity_id else None


@callback
def _async_enable_release(hass: HomeAssistant, entry: AirfiConfigEntry) -> None:
    """Enable the release of the emergency stop along with the button that turns it on.

    Home Assistant sets the entry up again after the user enables a button. A release the user disabled stays disabled.
    """
    activate = _async_registered(hass, entry, EMERGENCY_STOP_DESCRIPTIONS[0].key)
    release = _async_registered(hass, entry, RELEASE_DESCRIPTIONS[0].key)
    if (
        activate is not None
        and activate.disabled_by is None
        and release is not None
        and release.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    ):
        er.async_get(hass).async_update_entity(release.entity_id, disabled_by=None)


@callback
def _async_enabled_before(hass: HomeAssistant, entry: AirfiConfigEntry, key: str) -> bool:
    """Return whether the user enabled this button when releases up to 2.3.0 offered it on every unit.

    An enabled one stays: an automation pressing a deleted button would succeed while the fans run on. A disabled one
    is deleted, so that nobody enables it in vain, unless it is only disabled along with its device.
    """
    registered = _async_registered(hass, entry, key)
    if registered is None:
        return False
    if registered.disabled_by in (er.RegistryEntryDisabler.INTEGRATION, er.RegistryEntryDisabler.USER):
        er.async_get(hass).async_remove(registered.entity_id)
        return False
    return True
