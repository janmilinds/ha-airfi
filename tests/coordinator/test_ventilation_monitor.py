"""Test how the ventilation monitor judges a fan from its rotation speed over time."""

import pytest

from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.coordinator.ventilation import FAN_STANDS_SECONDS, VentilationMonitor

SUPPLY_RPM = 21
RUNNING_RPM = 1500


def _data(
    supply_rpm: int,
    *,
    extract_rpm: int = RUNNING_RPM,
    map_version: int = 300,
    fan_fault: int = 0,
    fireplace: int = 0,
) -> AirfiDeviceData:
    inputs = [0] * 47
    inputs[3 - 1] = map_version
    inputs[15 - 1] = fireplace
    inputs[19 - 1] = fan_fault
    inputs[SUPPLY_RPM - 1] = supply_rpm
    inputs[22 - 1] = extract_rpm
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


@pytest.mark.unit
def test_readings_during_a_reported_stop_do_not_count_once_it_ends() -> None:
    """A fan that stood while the unit reported a fault counts as turning as soon as the fault ends and it turns."""
    monitor = VentilationMonitor()
    for now in range(0, 4 * FAN_STANDS_SECONDS, 10):
        assert monitor.update(_data(0, fan_fault=1), now) is False

    assert monitor.update(_data(RUNNING_RPM), 4 * FAN_STANDS_SECONDS) is True


@pytest.mark.unit
def test_gap_in_polls_does_not_shorten_the_two_minutes() -> None:
    """After polls that failed, as while a unit restarts, a fan must read low for two minutes by the clock again."""
    before = [(-10.0 * index, RUNNING_RPM) for index in range(24, 0, -1)]
    after = [(300.0 + 10 * index, 0) for index in range(13)]

    results = _run([*before, *after])

    assert all(results[:-1])
    assert results[-1] is False


@pytest.mark.unit
def test_extract_fan_set_to_0_percent_by_the_fireplace_function_does_not_stand() -> None:
    """The fireplace function may stop the extract fan on purpose, and its low readings do not count once it ends."""
    monitor = VentilationMonitor()
    for now in range(0, 4 * FAN_STANDS_SECONDS, 10):
        assert monitor.update(_data(RUNNING_RPM, extract_rpm=0, fireplace=1), now) is True

    assert monitor.update(_data(RUNNING_RPM), 4 * FAN_STANDS_SECONDS) is True


@pytest.mark.unit
def test_supply_fan_still_stands_while_the_fireplace_function_is_on() -> None:
    """The fireplace function raises the pressure indoors, so a standing supply fan is no part of it."""
    monitor = VentilationMonitor()
    results = [monitor.update(_data(0, fireplace=1), now) for now in range(0, FAN_STANDS_SECONDS + 10, 10)]

    assert results[-1] is False
