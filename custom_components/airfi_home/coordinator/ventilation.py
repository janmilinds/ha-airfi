"""Follow from poll to poll whether both fans turn, and how long they have been stopped, by a command or otherwise."""

from collections import deque
from enum import StrEnum

from custom_components.airfi_home.const import ISSUE_VENTILATION_FAULT, UNEXPLAINED_STOP_ISSUE_SECONDS
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData

# Flags the unit sets while it has stopped its fans, or while one of them stands.
INPUT_REGISTER_EMERGENCY_STOP = 17
INPUT_REGISTER_FREEZING_RISK = 18
INPUT_REGISTER_FAN_FAULT = 19
INPUT_REGISTER_FIRE_RISK_ALARM = 39
STOP_FLAGS = (INPUT_REGISTER_EMERGENCY_STOP, INPUT_REGISTER_FREEZING_RISK, INPUT_REGISTER_FAN_FAULT)
# The fireplace function, which can set the extract fan to 0 % on purpose.
INPUT_REGISTER_OVERPRESSURE = 15
INPUT_REGISTER_EXTRACT_FAN_OUTPUT = 11
INPUT_REGISTER_SUPPLY_FAN_OUTPUT = 12
INPUT_REGISTER_SUPPLY_FAN_ROTATION = 21
INPUT_REGISTER_EXTRACT_FAN_ROTATION = 22
FAN_ROTATION_SPEEDS = (INPUT_REGISTER_SUPPLY_FAN_ROTATION, INPUT_REGISTER_EXTRACT_FAN_ROTATION)
FAN_OUTPUTS = {
    INPUT_REGISTER_SUPPLY_FAN_ROTATION: INPUT_REGISTER_SUPPLY_FAN_OUTPUT,
    INPUT_REGISTER_EXTRACT_FAN_ROTATION: INPUT_REGISTER_EXTRACT_FAN_OUTPUT,
}

# A fan stands when more than half of its readings over FAN_WINDOW_SECONDS are below FAN_STANDS_BELOW_RPM, and it first
# read low at least FAN_STANDS_SECONDS ago: neither a spike nor a passing 0 rpm, as after a firmware update, decides it.
FAN_STANDS_BELOW_RPM = 100
FAN_STANDS_SECONDS = 120
FAN_WINDOW_SECONDS = 2 * FAN_STANDS_SECONDS


class StopCause(StrEnum):
    """Why the fans stand although no command stopped them, from the most to the least specific."""

    FIRE_RISK_ALARM = "fire_risk_alarm"
    FREEZING_RISK = "freezing_risk"
    STOP_CIRCUIT = "stop_circuit"
    FAN_FAULT = "fan_fault"
    FAN_PROBLEM = "fan_problem"


def fault_issue_key(cause: StopCause, *, water_coil: bool) -> str:
    """Return the translation key of the issue that names the cause, with its own text for freezing without a coil."""
    if cause is StopCause.FREEZING_RISK and not water_coil:
        return f"{ISSUE_VENTILATION_FAULT}_{cause}_no_water_coil"
    return f"{ISSUE_VENTILATION_FAULT}_{cause}"


FAULT_ISSUE_CAUSES = {
    fault_issue_key(cause, water_coil=water_coil): cause for cause in StopCause for water_coil in (True, False)
}
"""The cause each translation key of the issue names, for a restart to take over."""


class FanReadings:
    """A fan's rotation speeds over the last FAN_WINDOW_SECONDS, judged by time rather than by the number of polls."""

    def __init__(self) -> None:
        """Start with no readings."""
        self._readings: deque[tuple[float, int]] = deque()
        self.low_since: float | None = None
        """When the fan first read low in its current stretch of low readings, or None."""

    def forget(self) -> None:
        """Start the count again."""
        self._readings.clear()
        self.low_since = None

    def stands(self, rotation_speed: int | None, now: float) -> bool:
        """Take in a reading, None when there is none to judge, and return whether the fan has read low for long."""
        if rotation_speed is None:
            self.forget()
            return False
        low_reading = rotation_speed < FAN_STANDS_BELOW_RPM
        if low_reading and self.low_since is None:
            self.low_since = now
        readings = self._readings
        readings.append((now, rotation_speed))
        # The newest reading from before the window stays, so that sparse polls still give two readings to judge by.
        while len(readings) > 1 and readings[1][0] <= now - FAN_WINDOW_SECONDS:
            readings.popleft()
        mostly_low = 2 * sum(reading < FAN_STANDS_BELOW_RPM for _, reading in readings) > len(readings)
        if not mostly_low and not low_reading:
            self.low_since = None
        return mostly_low and self.low_since is not None and now - self.low_since >= FAN_STANDS_SECONDS


class VentilationMonitor:
    """Separates a lasting stop from a passing reading by time, so that a missed poll does not start the count again."""

    def __init__(self) -> None:
        """Start with no fan standing and no stop."""
        self.stopped_since: float | None = None
        """When the fans were first seen stopped by a command, or None while no command stops them."""
        self.unexplained_stop: StopCause | None = None
        """Why a fan stands although no command stopped it, or None while nothing but a command stops them."""
        self.unexplained_since: float | None = None
        """When the fans were first seen standing for the reasons in unexplained_stop, or None."""
        self._alarms: set[StopCause] = set()
        self._freezing_since: float | None = None
        self._freezing_last: float | None = None
        self._running = {register: FanReadings() for register in FAN_ROTATION_SPEEDS}
        self._driven = {register: FanReadings() for register in FAN_ROTATION_SPEEDS}

    def update(self, data: AirfiDeviceData, now: float) -> bool:
        """Take in a poll and return whether both fans turn, as far as the unit's register map shows it."""
        if data.stopped_by_command:
            if self.stopped_since is None:
                self.stopped_since = now
            self._clear_unexplained()
            self._freezing_since = self._freezing_last = None
            for fan in (*self._running.values(), *self._driven.values()):
                fan.forget()
            return False
        self.stopped_since = None
        excused = INPUT_REGISTER_EXTRACT_FAN_ROTATION if data.input_register(INPUT_REGISTER_OVERPRESSURE) else None
        self._follow_unexplained(data, excused, now)
        if any(data.input_register(flag) for flag in STOP_FLAGS):
            for fan in self._running.values():
                fan.forget()
            return False
        standing = [
            fan.stands(None if register == excused else data.input_register(register), now)
            for register, fan in self._running.items()
        ]
        return not any(standing)

    def _follow_unexplained(self, data: AirfiDeviceData, excused: int | None, now: float) -> None:
        """Find why the fans stand without a command, and since when, keeping the start over a change of cause."""
        standing_since = [
            fan.low_since
            for register, fan in self._driven.items()
            if fan.stands(None if register == excused else self._driven_rotation_speed(data, register), now)
        ]
        stop_flag = bool(data.input_register(INPUT_REGISTER_EMERGENCY_STOP))
        freezing = self._freezing_stops(data, now)
        # With alarm acknowledgement on, the unit keeps its stop flag after the alarm itself has ended.
        if not stop_flag:
            self._alarms.clear()
        if stop_flag and data.input_register(INPUT_REGISTER_FIRE_RISK_ALARM):
            self._alarms.add(StopCause.FIRE_RISK_ALARM)
        if data.input_register(INPUT_REGISTER_FREEZING_RISK):
            self._alarms.add(StopCause.FREEZING_RISK)
        if stop_flag and StopCause.FIRE_RISK_ALARM in self._alarms:
            cause = StopCause.FIRE_RISK_ALARM
        elif freezing or (stop_flag and StopCause.FREEZING_RISK in self._alarms):
            cause = StopCause.FREEZING_RISK
        elif stop_flag:
            cause = StopCause.STOP_CIRCUIT
        elif data.input_register(INPUT_REGISTER_FAN_FAULT):
            cause = StopCause.FAN_FAULT
        elif standing_since:
            cause = StopCause.FAN_PROBLEM
        else:
            self._clear_unexplained()
            return
        self.unexplained_stop = cause
        starts = [now, *(since for since in standing_since if since is not None)]
        if freezing and self._freezing_since is not None:
            starts.append(self._freezing_since)
        if self.unexplained_since is not None:
            starts.append(self.unexplained_since)
        self.unexplained_since = min(starts)

    def _freezing_stops(self, data: AirfiDeviceData, now: float) -> bool:
        """Return whether the unit's freeze protection stops the fans.

        Stops less than the issue's delay apart count as one, so that a coil that freezes again each time the fans
        start counts like one that stays frozen.
        """
        last = self._freezing_last
        if data.input_register(INPUT_REGISTER_FREEZING_RISK):
            if last is None or now - last >= UNEXPLAINED_STOP_ISSUE_SECONDS:
                self._freezing_since = now
            self._freezing_last = now
            return True
        if last is None or self._freezing_since is None or now - last >= UNEXPLAINED_STOP_ISSUE_SECONDS:
            self._freezing_since = self._freezing_last = None
            return False
        return last - self._freezing_since >= UNEXPLAINED_STOP_ISSUE_SECONDS

    def restore_alarm(self, cause: str) -> None:
        """Take over an alarm a stop was named after before a restart: the unit may still hold it until it is reset."""
        if cause in (StopCause.FIRE_RISK_ALARM, StopCause.FREEZING_RISK):
            self._alarms.add(StopCause(cause))

    def _clear_unexplained(self) -> None:
        """Forget the stop without a command, which has ended or turned into one by a command."""
        self.unexplained_stop = None
        self.unexplained_since = None
        self._alarms.clear()

    @staticmethod
    def _driven_rotation_speed(data: AirfiDeviceData, register: int) -> int | None:
        """Return the fan's rotation speed while the unit drives it, or None while its output is 0 % or unknown."""
        if not data.input_register(FAN_OUTPUTS[register]):
            return None
        return data.input_register(register)
