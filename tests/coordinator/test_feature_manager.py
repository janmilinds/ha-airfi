"""Test feature manager behavior."""

import pytest

from custom_components.airfi_home.api.version import version_string
from custom_components.airfi_home.coordinator.feature_manager import AirfiFeatureManager, UnsupportedFirmwareError


@pytest.mark.unit
def test_feature_manager_initializes_supported_device() -> None:
    """Test that a supported device initializes and resolves register lengths."""
    manager = AirfiFeatureManager()

    manager.initialize("Airfi AIRFI-12345", [0, 381, 300])

    assert manager.firmware_version == "3.8.1"
    assert manager.modbus_register_version == "3.0.0"
    assert manager.get_register_lengths() == (47, 65)


@pytest.mark.unit
def test_feature_manager_rejects_unsupported_firmware() -> None:
    """Test that firmware version 3.2.0 is rejected."""
    manager = AirfiFeatureManager()

    with pytest.raises(UnsupportedFirmwareError, match="Firmware 3.2.0"):
        manager.initialize("Airfi AIRFI-12345", [0, 320, 300])


@pytest.mark.unit
@pytest.mark.parametrize("map_version", [pytest.param(140, id="1.4"), pytest.param(150, id="1.5")])
def test_feature_manager_rejects_a_register_map_older_than_2_0(map_version: int) -> None:
    """A unit on a register map older than 2.0, map 1.5 included, is refused."""
    manager = AirfiFeatureManager()

    with pytest.raises(UnsupportedFirmwareError, match="not supported"):
        manager.initialize("Airfi AIRFI-12345", [0, 381, map_version])


@pytest.mark.unit
def test_version_string_two_digit_register_value() -> None:
    """Test that a 2-digit register value produces correct version string."""
    assert version_string(27) == "2.7.0"


@pytest.mark.unit
def test_version_string_one_digit_register_value() -> None:
    """Test that a 1-digit register value produces correct version string."""
    assert version_string(5) == "5.0.0"


# ——— is_configuration_unsupported tests ———


@pytest.mark.unit
def test_is_configuration_unsupported_blocklisted_firmware() -> None:
    """Test that blocklisted firmware is detected as unsupported."""
    manager = AirfiFeatureManager()
    assert manager.is_configuration_unsupported("3.2.0", "3.0.0") is True


@pytest.mark.unit
def test_is_configuration_unsupported_old_modbus_version() -> None:
    """Test that a too-old Modbus version is detected as unsupported."""
    manager = AirfiFeatureManager()
    assert manager.is_configuration_unsupported("3.8.0", "1.0.0") is True


@pytest.mark.unit
def test_is_configuration_unsupported_supported_combination() -> None:
    """Test that a supported firmware + modbus combination passes."""
    manager = AirfiFeatureManager()
    assert manager.is_configuration_unsupported("3.8.0", "3.0.0") is False
