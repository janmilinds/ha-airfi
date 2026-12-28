"""Test feature manager behavior."""

import pytest

from custom_components.airfi_home.api.version import version_string
from custom_components.airfi_home.coordinator.feature_manager import (
    AirfiFeatureManager,
    InvalidDeviceDataError,
    UnsupportedFirmwareError,
)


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
def test_feature_manager_rejects_short_lookup_payload() -> None:
    """Test that incomplete lookup data fails validation."""
    manager = AirfiFeatureManager()

    with pytest.raises(InvalidDeviceDataError, match="Expected 3 lookup registers"):
        manager.initialize("Airfi AIRFI-12345", [0, 381])


@pytest.mark.unit
def test_version_string_two_digit_register_value() -> None:
    """Test that a 2-digit register value produces correct version string."""
    assert version_string(27) == "2.7.0"


@pytest.mark.unit
def test_version_string_one_digit_register_value() -> None:
    """Test that a 1-digit register value produces correct version string."""
    assert version_string(5) == "5.0.0"


# ——— Feature flag tests ———


@pytest.mark.unit
def test_feature_flags_all_false_before_initialize() -> None:
    """Test that all feature flags are False before initialize() is called."""
    manager = AirfiFeatureManager()

    assert manager.has_feature("boost") is False


@pytest.mark.unit
@pytest.mark.parametrize(
    ("map_version", "expected"),
    [
        pytest.param(270, False, id="2.7"),
        pytest.param(280, True, id="2.8"),
        pytest.param(290, True, id="2.9"),
        pytest.param(340, True, id="3.4"),
    ],
)
def test_feature_flags_boost_needs_register_map_2_8(map_version: int, *, expected: bool) -> None:
    """The boost registers arrive with register map 2.8."""
    manager = AirfiFeatureManager()
    manager.initialize("Airfi AIRFI-12345", [0, 381, map_version])

    assert manager.has_feature("boost") is expected


@pytest.mark.unit
@pytest.mark.parametrize(
    ("map_version", "expected"),
    [
        pytest.param(280, False, id="2.8"),
        pytest.param(290, False, id="2.9"),
        pytest.param(300, True, id="3.0"),
        pytest.param(360, True, id="3.6"),
    ],
)
def test_feature_flags_stop_by_speed_needs_register_map_3_0(map_version: int, *, expected: bool) -> None:
    """The stop is offered on every model from register map 3.0, which firmware 3.8.0 brings."""
    manager = AirfiFeatureManager()
    manager.initialize("Airfi AIRFI-12345", [0, 381, map_version])

    assert manager.has_feature("stop_by_speed") is expected


@pytest.mark.unit
def test_feature_flags_unknown_feature_returns_false() -> None:
    """Test that has_feature returns False for unknown feature names."""
    manager = AirfiFeatureManager()
    manager.initialize("Airfi AIRFI-12345", [0, 381, 270])

    assert manager.has_feature("nonexistent_feature") is False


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


@pytest.mark.unit
def test_is_configuration_unsupported_empty_modbus_version() -> None:
    """Test that an empty modbus version only checks firmware blocklist."""
    manager = AirfiFeatureManager()
    assert manager.is_configuration_unsupported("3.8.0", "") is False
    assert manager.is_configuration_unsupported("3.2.0", "") is True
