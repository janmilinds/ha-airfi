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


def register_address(prefix: str, address: int) -> str:
    """Return a Modbus register address in the form the unit's register map uses, such as 4x00012."""
    return f"{prefix}{address:05d}"


def version_tuple(register_value: int) -> tuple[int, int, int]:
    """Convert a Modbus register value to a semantic version tuple.

    Airfi encodes versions as up to 3-digit integers where each digit
    maps to a version component: ``270`` → ``(2, 7, 0)``.  Values with
    fewer than 3 digits are zero-padded on the right (``15`` → ``(1, 5, 0)``).
    Only the first 3 digits are used; values ≥ 1000 are truncated.

    A two-digit part cannot be told apart from a higher version. According to the unit's firmware, not yet seen on a
    unit, the value is major * 100 + minor * 10 + patch: 4.3.10 would arrive as ``440`` and read ``(4, 4, 0)``, and an
    update from it to 4.4.0 would go unnoticed.
    """
    digits = str(max(0, register_value))[:3]
    parts = [int(d) for d in digits]
    while len(parts) < 3:
        parts.append(0)
    return parts[0], parts[1], parts[2]


def version_string(register_value: int) -> str:
    """Convert a Modbus register value to a version string.

    Example: 270 -> "2.7.0"
    """
    major, minor, patch = version_tuple(register_value)
    return f"{major}.{minor}.{patch}"


__all__ = [
    "has_water_coil",
    "masked_serial",
    "register_address",
    "unit_device",
    "unit_name",
    "version_string",
    "version_tuple",
]
