"""Test how the ventilation monitor judges a fan from its rotation speed over time."""

import pytest

from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.coordinator.ventilation import FAN_STANDS_SECONDS, VentilationMonitor

SUPPLY_RPM = 21
RUNNING_RPM = 1500


def _data(supply_rpm: int, *, map_version: int = 300) -> AirfiDeviceData:
    inputs = [0] * 47
    inputs[3 - 1] = map_version
    inputs[SUPPLY_RPM - 1] = supply_rpm
    inputs[22 - 1] = RUNNING_RPM
    holdings = [0] * 65
    holdings[1 - 1] = 3
    return AirfiDeviceData("3.8.1", "3.0.0", holdings, inputs)


def _run(readings: list[tuple[float, int]]) -> list[bool]:
    monitor = VentilationMonitor()
    return [monitor.update(_data(rpm), now) for now, rpm in readings]


def _every_10_s(*rpms: int) -> list[tuple[float, int]]:
    return [(10.0 * index, rpm) for index, rpm in enumerate(rpms)]


@pytest.mark.unit
def test_spikes_do_not_hide_a_fan_that_stands() -> None:
    """A fan that mostly reads under the limit stands, even with a reading far above it now and then."""
    results = _run(_every_10_s(*[0, 600, 0, 0] * 4))

    assert results[-1] is False


@pytest.mark.unit
def test_a_passing_low_reading_does_not_stop_a_turning_fan() -> None:
    """A fan that mostly turns keeps turning, however low a passing reading is."""
    results = _run(_every_10_s(*[RUNNING_RPM, 0, RUNNING_RPM] * 6))

    assert all(results)


@pytest.mark.unit
def test_half_low_is_not_standing() -> None:
    """More than half of the readings must be low; exactly half is not enough."""
    results = _run([(0, 0), (40, RUNNING_RPM), (80, 0), (FAN_STANDS_SECONDS, RUNNING_RPM)])

    assert all(results)


@pytest.mark.unit
def test_fan_turns_again_once_most_readings_are_high() -> None:
    """A fan that starts again counts as turning once its high readings outnumber the low ones of the last four minutes."""
    standing = [0] * 13
    results = _run(_every_10_s(*standing, *[RUNNING_RPM] * 13))

    assert results[len(standing) - 1] is False
    assert results[-2] is False
    assert results[-1] is True


@pytest.mark.unit
def test_sparse_polls_need_two_low_readings_two_minutes_apart() -> None:
    """With the polls far apart, the reading before the window is still taken in, so one reading never decides."""
    assert _run([(0, 0)]) == [True]
    assert _run([(0, 0), (FAN_STANDS_SECONDS * 3, 0)]) == [True, False]
    assert _run([(0, RUNNING_RPM), (FAN_STANDS_SECONDS * 3, 0), (FAN_STANDS_SECONDS * 6, 0)]) == [True, True, False]


@pytest.mark.unit
def test_map_without_rotation_speeds_forgets_the_readings() -> None:
    """Readings from before a map without rotation speeds do not count once the map reports them again."""
    monitor = VentilationMonitor()
    monitor.update(_data(0), 0)
    monitor.update(_data(0, map_version=290), 100)

    assert monitor.update(_data(0), FAN_STANDS_SECONDS + 10) is True
