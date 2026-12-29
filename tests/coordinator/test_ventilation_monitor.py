"""Test how the ventilation monitor judges a fan from its rotation speed over time, and why it stands."""

import pytest

from custom_components.airfi_home.api import registers
from custom_components.airfi_home.const import UNEXPLAINED_STOP_ISSUE_SECONDS
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.coordinator.ventilation import (
    FAN_STANDS_SECONDS,
    StopCause,
    VentilationMonitor,
    VentilationState,
)

RUNNING_RPM = 1500


def _data(
    supply_rpm: int,
    *,
    extract_rpm: int = RUNNING_RPM,
    map_version: int = 300,
    fan_fault: int = 0,
    fireplace: int = 0,
    supply_output: int = 50,
    extract_output: int = 50,
    emergency_stop: int = 0,
    fire_risk_alarm: int = 0,
    freezing_risk: int = 0,
    acknowledgement: int = 0,
    speed: int = 3,
) -> AirfiDeviceData:
    """Return a poll; during any emergency stop the unit reads speed 0 and forced control 1."""
    inputs = [0] * 47
    inputs[3 - 1] = map_version
    inputs[registers.EXTRACT_FAN_OUTPUT.address - 1] = extract_output
    inputs[registers.SUPPLY_FAN_OUTPUT.address - 1] = supply_output
    inputs[registers.OVERPRESSURE.address - 1] = fireplace
    inputs[registers.EMERGENCY_STOP.address - 1] = emergency_stop
    inputs[registers.FREEZING_RISK_ALARM.address - 1] = freezing_risk
    inputs[registers.FAN_FAULT.address - 1] = fan_fault
    inputs[registers.SUPPLY_FAN_ROTATION_SPEED.address - 1] = supply_rpm
    inputs[registers.EXTRACT_FAN_ROTATION_SPEED.address - 1] = extract_rpm
    inputs[registers.FIRE_RISK_ALARM.address - 1] = fire_risk_alarm
    holdings = [0] * 65
    holdings[registers.FAN_SPEED.address - 1] = 0 if emergency_stop else speed
    holdings[registers.FORCED_CONTROL.address - 1] = emergency_stop
    holdings[registers.ALARM_ACKNOWLEDGEMENT.address - 1] = acknowledgement
    return AirfiDeviceData("3.8.1", "3.0.0", holdings, inputs)


def _run(readings: list[tuple[float, int]]) -> list[bool]:
    monitor = VentilationMonitor()
    return [monitor.update(_data(rpm), now).running for now, rpm in readings]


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

    assert monitor.update(_data(0), FAN_STANDS_SECONDS + 10).running is True


@pytest.mark.unit
def test_readings_during_a_reported_stop_do_not_count_once_it_ends() -> None:
    """A fan that stood while the unit reported a fault counts as turning as soon as the fault ends and it turns."""
    monitor = VentilationMonitor()
    for now in range(0, 4 * FAN_STANDS_SECONDS, 10):
        assert monitor.update(_data(0, fan_fault=1), now).running is False

    assert monitor.update(_data(RUNNING_RPM), 4 * FAN_STANDS_SECONDS).running is True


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
        assert monitor.update(_data(RUNNING_RPM, extract_rpm=0, fireplace=1), now).running is True

    assert monitor.update(_data(RUNNING_RPM), 4 * FAN_STANDS_SECONDS).running is True


@pytest.mark.unit
def test_supply_fan_still_stands_while_the_fireplace_function_is_on() -> None:
    """The fireplace function raises the pressure indoors, so a standing supply fan is no part of it."""
    monitor = VentilationMonitor()
    results = [monitor.update(_data(0, fireplace=1), now).running for now in range(0, FAN_STANDS_SECONDS + 10, 10)]

    assert results[-1] is False


@pytest.mark.unit
def test_driven_fan_that_stands_is_an_unexplained_stop_from_its_first_low_reading() -> None:
    """A fan the unit drives that stands is a stop no command explains, timed from when it first read low."""
    monitor = VentilationMonitor()
    for now in range(0, FAN_STANDS_SECONDS, 10):
        monitor.update(_data(0), now)
        assert monitor.unexplained_stop is None

    monitor.update(_data(0), FAN_STANDS_SECONDS)

    assert monitor.unexplained_stop is StopCause.FAN_PROBLEM
    assert monitor.unexplained_since == 0


@pytest.mark.unit
@pytest.mark.parametrize(
    ("data", "running"),
    [(_data(0, supply_output=0), False), (_data(RUNNING_RPM, extract_rpm=0, fireplace=1), True)],
    ids=["output_0_percent", "fireplace_function"],
)
def test_fan_the_unit_does_not_drive_is_no_unexplained_stop(data: AirfiDeviceData, running: bool) -> None:
    """A fan set to 0 %, or the extract fan during the fireplace function, may stand on purpose."""
    monitor = VentilationMonitor()
    for now in range(0, 3 * FAN_STANDS_SECONDS, 10):
        state = monitor.update(data, now)

    assert state == VentilationState(running=running)
    assert monitor.unexplained_stop is None
    assert monitor.unexplained_since is None


@pytest.mark.unit
def test_low_readings_at_0_percent_do_not_count_once_the_unit_drives_the_fan() -> None:
    """A fan that stood at 0 % gets its full two minutes once the unit drives it again."""
    monitor = VentilationMonitor()
    for now in range(0, 3 * FAN_STANDS_SECONDS, 10):
        monitor.update(_data(0, supply_output=0), now)

    monitor.update(_data(0), 3 * FAN_STANDS_SECONDS)

    assert monitor.unexplained_stop is None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("fire_risk_alarm", "cause"),
    [(0, StopCause.EMERGENCY_STOP), (1, StopCause.FIRE_RISK_ALARM)],
)
def test_emergency_stop_names_its_cause_at_once(fire_risk_alarm: int, cause: StopCause) -> None:
    """It counts from the first poll that shows it, and is no stop by speed 0 although the speed reads 0."""
    monitor = VentilationMonitor()
    monitor.update(_data(0, extract_rpm=0, emergency_stop=1, fire_risk_alarm=fire_risk_alarm), 50)

    assert monitor.stopped_since is None
    assert monitor.unexplained_stop is cause
    assert monitor.unexplained_since == 50


@pytest.mark.unit
def test_fan_fault_that_comes_and_goes_keeps_the_time_from_the_first_low_reading() -> None:
    """The unit clears E3 and E4 at the first reading over 50 rpm, so a crawling fan must not start the count again."""
    monitor = VentilationMonitor()
    causes = []
    for index, now in enumerate(range(0, 10 * FAN_STANDS_SECONDS, 10)):
        spike = index % 6 == 5
        monitor.update(_data(60 if spike else 0, fan_fault=int(index >= 12 and not spike)), now)
        causes.append(monitor.unexplained_stop)

    assert StopCause.FAN_FAULT in causes
    assert None not in causes[12:]
    assert monitor.unexplained_since == 0


@pytest.mark.unit
def test_cause_follows_the_unit_and_keeps_the_start() -> None:
    """A fan that stands and then gets a fault report keeps the time the stop began."""
    monitor = VentilationMonitor()
    for now in range(0, FAN_STANDS_SECONDS + 10, 10):
        monitor.update(_data(0), now)
    assert monitor.unexplained_stop is StopCause.FAN_PROBLEM

    monitor.update(_data(0, fan_fault=1), FAN_STANDS_SECONDS + 10)

    assert monitor.unexplained_stop is StopCause.FAN_FAULT
    assert monitor.unexplained_since == 0


@pytest.mark.unit
def test_stop_by_speed_0_takes_over_and_its_readings_do_not_count_after_it() -> None:
    """A stop by speed 0 is not unexplained, and the low readings it left do not count once the fans start."""
    monitor = VentilationMonitor()
    for now in range(0, FAN_STANDS_SECONDS + 10, 10):
        monitor.update(_data(0), now)
    for now in range(FAN_STANDS_SECONDS + 10, 4 * FAN_STANDS_SECONDS, 10):
        monitor.update(_data(0, extract_rpm=0, speed=0), now)
        assert monitor.unexplained_stop is None

    monitor.update(_data(0), 4 * FAN_STANDS_SECONDS)

    assert monitor.unexplained_stop is None
    assert monitor.unexplained_since is None


@pytest.mark.unit
def test_map_without_rotation_speeds_still_reports_the_flags() -> None:
    """On a map before 3.0 only the unit's own flags show a stop no command explains."""
    monitor = VentilationMonitor()
    for now in range(0, 3 * FAN_STANDS_SECONDS, 10):
        monitor.update(_data(0, map_version=290), now)
    assert monitor.unexplained_stop is None

    monitor.update(_data(0, map_version=290, fan_fault=1), 3 * FAN_STANDS_SECONDS)

    assert monitor.unexplained_stop is StopCause.FAN_FAULT


@pytest.mark.unit
def test_unexplained_stop_ends_once_the_fans_turn() -> None:
    """The stop ends when no flag is on and most readings are over the limit again."""
    monitor = VentilationMonitor()
    for now in range(0, FAN_STANDS_SECONDS + 10, 10):
        monitor.update(_data(0), now)
    for now in range(FAN_STANDS_SECONDS + 10, 4 * FAN_STANDS_SECONDS, 10):
        monitor.update(_data(RUNNING_RPM), now)

    assert monitor.unexplained_stop is None
    assert monitor.unexplained_since is None


def _freezing(monitor: VentilationMonitor, start: int, end: int, *, on: bool, emergency_stop: int = 0) -> None:
    """Poll every 10 s from start to end, with the freeze protection on or off; its stop sets both outputs to 0 %."""
    output = 0 if on else 50
    rpm = 0 if on else RUNNING_RPM
    for now in range(start, end, 10):
        monitor.update(
            _data(
                rpm,
                extract_rpm=rpm,
                supply_output=output,
                extract_output=output,
                freezing_risk=int(on),
                emergency_stop=emergency_stop,
            ),
            now,
        )


@pytest.mark.unit
def test_short_freeze_protection_stop_ends_with_the_protection() -> None:
    """A coil that warms up again in a few minutes leaves no stop behind once the fans run."""
    monitor = VentilationMonitor()
    _freezing(monitor, 0, 180, on=True)
    assert monitor.unexplained_stop is StopCause.FREEZING_RISK
    assert monitor.unexplained_since == 0

    _freezing(monitor, 180, 190, on=False)

    assert monitor.unexplained_stop is None


@pytest.mark.unit
def test_freeze_protection_that_trips_again_and_again_counts_as_one_stop() -> None:
    """A coil that freezes each time the fans start is a stop from its first trip, and stays one while the fans run."""
    monitor = VentilationMonitor()
    for start in range(0, 2 * UNEXPLAINED_STOP_ISSUE_SECONDS, 420):
        _freezing(monitor, start, start + 180, on=True)
        _freezing(monitor, start + 180, start + 420, on=False)

    assert monitor.unexplained_stop is StopCause.FREEZING_RISK
    assert monitor.unexplained_since == 0

    _freezing(monitor, 2 * UNEXPLAINED_STOP_ISSUE_SECONDS, 3 * UNEXPLAINED_STOP_ISSUE_SECONDS, on=False)

    assert monitor.unexplained_stop is None


@pytest.mark.unit
@pytest.mark.parametrize(
    ("alarm", "cause"),
    [("fire_risk_alarm", StopCause.FIRE_RISK_ALARM), ("freezing_risk", StopCause.FREEZING_RISK)],
)
def test_alarm_the_unit_holds_until_acknowledged_keeps_its_cause(alarm: str, cause: StopCause) -> None:
    """With alarm acknowledgement on, the stop flag stays after the alarm ends, and the alarm is still the cause."""
    monitor = VentilationMonitor()
    monitor.update(_data(0, extract_rpm=0, emergency_stop=1, acknowledgement=1, **{alarm: 1}), 0)

    for now in range(10, 2 * UNEXPLAINED_STOP_ISSUE_SECONDS, 10):
        state = monitor.update(
            _data(0, extract_rpm=0, supply_output=0, extract_output=0, emergency_stop=1, acknowledgement=1), now
        )

    assert state == VentilationState(running=False, stop_cause=cause, held_by_alarm=True)
    assert monitor.unexplained_stop is cause
    assert monitor.unexplained_since == 0


@pytest.mark.unit
@pytest.mark.parametrize(
    ("alarm", "cause"),
    [("fire_risk_alarm", StopCause.FIRE_RISK_ALARM), ("freezing_risk", StopCause.FREEZING_RISK)],
)
def test_brief_alarm_does_not_keep_naming_a_stop_the_unit_does_not_hold(alarm: str, cause: StopCause) -> None:
    """Without acknowledgement an alarm's stop ends with it, so one that lasts past the next poll had another cause."""
    monitor = VentilationMonitor()
    monitor.update(_data(0, extract_rpm=0, emergency_stop=1), 0)
    assert monitor.unexplained_stop is StopCause.EMERGENCY_STOP
    monitor.update(_data(0, extract_rpm=0, emergency_stop=1, **{alarm: 1}), 10)
    assert monitor.unexplained_stop is cause

    monitor.update(_data(0, extract_rpm=0, emergency_stop=1), 20)
    assert monitor.unexplained_stop is cause
    monitor.update(_data(0, extract_rpm=0, emergency_stop=1), 30)

    assert monitor.unexplained_stop is StopCause.EMERGENCY_STOP
    assert monitor.unexplained_since == 0


@pytest.mark.unit
def test_alarm_that_has_ended_does_not_name_a_later_stop() -> None:
    """Once the stop flag drops, a later emergency stop is not put down to the earlier alarm."""
    monitor = VentilationMonitor()
    for now in range(0, FAN_STANDS_SECONDS + 10, 10):
        monitor.update(_data(0), now)
    monitor.update(_data(0, extract_rpm=0, emergency_stop=1, fire_risk_alarm=1), FAN_STANDS_SECONDS + 10)
    monitor.update(_data(0), FAN_STANDS_SECONDS + 20)
    assert monitor.unexplained_stop is StopCause.FAN_PROBLEM

    monitor.update(_data(0, extract_rpm=0, emergency_stop=1), FAN_STANDS_SECONDS + 30)

    assert monitor.unexplained_stop is StopCause.EMERGENCY_STOP


@pytest.mark.unit
@pytest.mark.parametrize(
    ("restored", "acknowledgement", "cause"),
    [
        ("fire_risk_alarm", 1, StopCause.FIRE_RISK_ALARM),
        ("freezing_risk", 1, StopCause.FREEZING_RISK),
        ("fan_fault", 1, StopCause.EMERGENCY_STOP),
        ("unknown", 1, StopCause.EMERGENCY_STOP),
        ("fire_risk_alarm", 0, StopCause.EMERGENCY_STOP),
    ],
)
def test_restored_alarm_names_a_held_stop(restored: str, acknowledgement: int, cause: StopCause) -> None:
    """An alarm named before a restart names the stop the unit still holds; any other cause is not taken over."""
    monitor = VentilationMonitor()
    monitor.restore_alarm(restored)

    monitor.update(_data(0, extract_rpm=0, emergency_stop=1, acknowledgement=acknowledgement), 0)

    assert monitor.unexplained_stop is cause


@pytest.mark.unit
def test_restored_alarm_is_forgotten_once_the_stop_flag_is_off() -> None:
    """A restored alarm does not name a later stop once the unit has released the one it held."""
    monitor = VentilationMonitor()
    monitor.restore_alarm(StopCause.FIRE_RISK_ALARM)
    monitor.update(_data(RUNNING_RPM, acknowledgement=1), 0)

    monitor.update(_data(0, extract_rpm=0, emergency_stop=1, acknowledgement=1), 10)

    assert monitor.unexplained_stop is StopCause.EMERGENCY_STOP


@pytest.mark.unit
def test_own_stop_during_a_fan_fault_counts_from_the_stop() -> None:
    """The issue says how long ago the stop was turned on, which an earlier fan fault does not change."""
    monitor = VentilationMonitor()
    monitor.update(_data(0, fan_fault=1), 0)
    monitor.own_stop = True

    monitor.update(_data(0, extract_rpm=0, emergency_stop=1), 2400)

    assert monitor.unexplained_stop is StopCause.OWN_EMERGENCY_STOP
    assert monitor.unexplained_since == 2400


@pytest.mark.unit
def test_own_stop_counts_again_from_the_end_of_an_alarm() -> None:
    """The alarm had an issue of its own, so the reminder about the stop can wait."""
    monitor = VentilationMonitor()
    monitor.own_stop = True
    monitor.update(_data(0, extract_rpm=0, emergency_stop=1), 0)
    monitor.update(_data(0, extract_rpm=0, emergency_stop=1, fire_risk_alarm=1), 10)
    for now in (20, 30):
        monitor.update(_data(0, extract_rpm=0, emergency_stop=1), now)

    assert monitor.unexplained_stop is StopCause.OWN_EMERGENCY_STOP
    assert monitor.unexplained_since == 30


@pytest.mark.unit
def test_long_freeze_that_has_ended_does_not_name_an_own_stop() -> None:
    """The release refuses a stop by the freeze protection, so an alarm that is over must not keep naming one."""
    monitor = VentilationMonitor()
    monitor.own_stop = True
    _freezing(monitor, 0, 2 * UNEXPLAINED_STOP_ISSUE_SECONDS, on=True, emergency_stop=1)
    assert monitor.unexplained_stop is StopCause.FREEZING_RISK

    for now in (0, 10):
        monitor.update(_data(0, extract_rpm=0, emergency_stop=1), 2 * UNEXPLAINED_STOP_ISSUE_SECONDS + now)

    assert monitor.unexplained_stop is StopCause.OWN_EMERGENCY_STOP


@pytest.mark.unit
def test_state_names_no_cause_while_the_fans_run_between_two_freezes() -> None:
    """The monitor still remembers the freeze for the repair issue, but nothing keeps the fans stopped."""
    monitor = VentilationMonitor()
    _freezing(monitor, 0, UNEXPLAINED_STOP_ISSUE_SECONDS + 10, on=True)

    state = monitor.update(_data(RUNNING_RPM), UNEXPLAINED_STOP_ISSUE_SECONDS + 10)

    assert monitor.unexplained_stop is StopCause.FREEZING_RISK
    assert state == VentilationState(running=True)


@pytest.mark.unit
def test_fan_that_stops_after_a_long_freeze_is_the_cause_from_then_on() -> None:
    """The freeze is only remembered in case the coil freezes again, and the fans have run since it ended."""
    monitor = VentilationMonitor()
    ended = UNEXPLAINED_STOP_ISSUE_SECONDS + 100
    _freezing(monitor, 0, ended, on=True)
    _freezing(monitor, ended, ended + 100, on=False)
    assert monitor.unexplained_stop is StopCause.FREEZING_RISK

    state = monitor.update(_data(0, fan_fault=1), ended + 100)

    assert state == VentilationState(running=False, stop_cause=StopCause.FAN_FAULT)
    assert monitor.unexplained_since == ended + 100

    for now in range(ended + 110, ended + 110 + FAN_STANDS_SECONDS, 10):
        monitor.update(_data(0), now)

    assert monitor.unexplained_stop is StopCause.FAN_PROBLEM
    assert monitor.unexplained_since == ended + 100


@pytest.mark.unit
def test_short_freeze_does_not_restart_the_time_of_a_fan_that_stood_all_along() -> None:
    """The unit keeps the fan fault on until the fan turns, so the repair issue about it has to stay due."""
    monitor = VentilationMonitor()
    long = UNEXPLAINED_STOP_ISSUE_SECONDS + 100
    for now in range(0, long, 10):
        monitor.update(_data(0, fan_fault=1), now)
    for now in range(long, long + 50, 10):
        monitor.update(
            _data(0, extract_rpm=0, supply_output=0, extract_output=0, fan_fault=1, freezing_risk=1),
            now,
        )
    assert monitor.unexplained_stop is StopCause.FREEZING_RISK

    monitor.update(_data(0, fan_fault=1), long + 50)

    assert monitor.unexplained_stop is StopCause.FAN_FAULT
    assert monitor.unexplained_since == 0


@pytest.mark.unit
def test_state_names_no_cause_for_a_fan_set_to_0_percent_soon_after_a_long_freeze() -> None:
    """The freeze is over, and another system keeps the fan stopped."""
    monitor = VentilationMonitor()
    ended = UNEXPLAINED_STOP_ISSUE_SECONDS + 100
    _freezing(monitor, 0, ended, on=True)
    for now in range(ended, ended + FAN_STANDS_SECONDS + 10, 10):
        state = monitor.update(_data(0, supply_output=0), now)

    assert monitor.unexplained_stop is StopCause.FREEZING_RISK
    assert state == VentilationState(running=False)
