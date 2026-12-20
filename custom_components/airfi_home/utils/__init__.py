"""Utils package for Airfi."""

from typing import TYPE_CHECKING

from custom_components.airfi_home.const import CONF_MODEL_NAME, DOMAIN
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.redact import partial_redact


def normalized_serial(serial: str | int) -> str | None:
    """Return a serial number as the unit announces it, digits without leading zeros; None when it is not all digits."""
    text = str(serial).strip()
    return str(int(text)) if text.isdecimal() else None


def masked_serial(serial: object) -> str:
    """Return a serial number for a log line: its last four characters, or fully masked when it is short."""
    return partial_redact(str(serial), unmasked_prefix=0, unmasked_suffix=4)


@callback
def unit_device(hass: HomeAssistant, entry: ConfigEntry) -> dr.DeviceEntry | None:
    """Return the unit's device, or None before its entities have created it."""
    if TYPE_CHECKING:
        assert entry.unique_id is not None
    return dr.async_get(hass).async_get_device_by_identifier((DOMAIN, entry.unique_id), entry.entry_id)


@callback
def unit_name(hass: HomeAssistant, entry: ConfigEntry) -> str:
    """Return the name the unit's device shows: the one the user gave it on its page, or the one it was added with."""
    device = unit_device(hass, entry)
    name: str = (device and device.name_by_user) or entry.data.get(CONF_NAME, entry.title)
    return name


def has_water_coil(entry: ConfigEntry) -> bool:
    """Return whether the unit's model has a water coil; False for an entry without a model name."""
    return "Water" in entry.data.get(CONF_MODEL_NAME, "")


__all__ = [
    "has_water_coil",
    "masked_serial",
    "unit_device",
    "unit_name",
]
