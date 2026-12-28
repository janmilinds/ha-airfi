"""Decide whether a unit's software is supported, and how many registers its Modbus map version has."""

from packaging import version

from custom_components.airfi_home.api.register_map import MapVersion, register_lengths
from custom_components.airfi_home.api.version import version_string, version_tuple
from custom_components.airfi_home.const import LOGGER


class AirfiDeviceError(Exception):
    """Base exception for device validation errors."""


class InvalidDeviceDataError(AirfiDeviceError):
    """Raised when the lookup registers hold no version."""


class UnsupportedFirmwareError(AirfiDeviceError):
    """Raised when the firmware or Modbus map version is unsupported."""


class AirfiFeatureManager:
    """Manage device features and validation based on firmware version."""

    # Minimum supported Modbus protocol version
    MIN_MODBUS_VERSION = "2.0.0"

    # Firmware versions with known issues (not supported)
    UNSUPPORTED_FIRMWARE_VERSIONS = {"3.2.0"}

    def __init__(self) -> None:
        """Initialize the feature manager."""
        self.firmware_version = ""
        self.modbus_register_version = ""
        self.hw_version = ""
        self.map_version: MapVersion = (0, 0, 0)

    def initialize(self, device_name: str, lookup_registers: list[int]) -> None:
        """Initialize and validate device based on lookup registers.

        Args:
            device_name: Display name for logging.
            lookup_registers: Input registers 1-3 from device.

        Raises:
            InvalidDeviceDataError: If the lookup registers hold no version.
            UnsupportedFirmwareError: If firmware version is not supported.

        """
        # registers[0] = hardware version (3x00001)
        # registers[1] = firmware version, registers[2] = modbus map version
        self.hw_version = version_string(lookup_registers[0])
        self.firmware_version = version_string(lookup_registers[1])
        self.modbus_register_version = version_string(lookup_registers[2])
        self.map_version = version_tuple(lookup_registers[2])

        self.check_supported(lookup_registers)
        self._log_device_info(device_name)

    def get_register_lengths(self) -> tuple[int, int]:
        """Get input and holding register counts based on modbus map version.

        Returns:
            Tuple of (input_register_count, holding_register_count).

        """
        input_len, holding_len = register_lengths(self.map_version)
        LOGGER.debug(
            "Setting input register length to %d and holding register length to %d",
            input_len,
            holding_len,
        )
        return (input_len, holding_len)

    @classmethod
    def check_supported(cls, lookup_registers: list[int]) -> None:
        """Reject a unit whose software this integration does not support.

        Args:
            lookup_registers: Input registers 1-3 from device.

        Raises:
            InvalidDeviceDataError: If the lookup registers hold no version.
            UnsupportedFirmwareError: If the firmware is blocklisted or the register map is older than 2.0.

        """
        if 0 in (lookup_registers[1], lookup_registers[2]):
            msg = f"Lookup registers {lookup_registers[1:]} hold no firmware and register map version"
            raise InvalidDeviceDataError(msg)
        firmware_version = version_string(lookup_registers[1])
        modbus_register_version = version_string(lookup_registers[2])
        if cls.is_configuration_unsupported(firmware_version, modbus_register_version):
            msg = f"Firmware {firmware_version} with register map {modbus_register_version} is not supported"
            raise UnsupportedFirmwareError(msg)

    @classmethod
    def is_configuration_unsupported(cls, firmware_version: str, modbus_register_version: str) -> bool:
        """Check whether firmware or modbus version is unsupported.

        Combines the firmware blocklist check with the minimum Modbus version
        check so runtime validation catches both cases.
        """
        if firmware_version in cls.UNSUPPORTED_FIRMWARE_VERSIONS:
            return True
        return version.parse(modbus_register_version) < version.parse(cls.MIN_MODBUS_VERSION)

    def _log_device_info(self, device_name: str) -> None:
        """Log the unit's software versions.

        Args:
            device_name: Display name for logging.

        """
        LOGGER.debug(
            "%s: firmware %s, register map %s",
            device_name,
            self.firmware_version,
            self.modbus_register_version,
        )


__all__ = ["AirfiFeatureManager"]
