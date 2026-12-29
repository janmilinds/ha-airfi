"""Follow from poll to poll whether both fans turn, and how long they have been stopped, by speed 0 or otherwise."""

from collections import deque
from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

from custom_components.airfi_home.api.registers import (
    ALARM_ACKNOWLEDGEMENT,
    EXTRACT_FAN_OUTPUT,
    EXTRACT_FAN_ROTATION_SPEED,
    FAN_FAULT,
    FIRE_RISK_ALARM,
    FREEZING_RISK_ALARM,
    OVERPRESSURE,
    SUPPLY_FAN_OUTPUT,
    SUPPLY_FAN_ROTATION_SPEED,
    Register,
)
from custom_components.airfi_home.const import UNEXPLAINED_STOP_ISSUE_SECONDS

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData

# Flags the unit sets while it has stopped its fans, or while one of them stands.
STOP_FLAGS = (FREEZING_RISK_ALARM, FAN_FAULT)
FAN_ROTATION_SPEEDS = (SUPPLY_FAN_ROTATION_SPEED, EXTRACT_FAN_ROTATION_SPEED)
FAN_OUTPUTS = {
    SUPPLY_FAN_ROTATION_SPEED: SUPPLY_FAN_OUTPUT,
    EXTRACT_FAN_ROTATION_SPEED: EXTRACT_FAN_OUTPUT,
}

# A fan stands when more than half of its readings over FAN_WINDOW_SECONDS are below FAN_STANDS_BELOW_RPM, and it first
# read low at least FAN_STANDS_SECONDS ago: neither a spike nor a passing 0 rpm, as after a firmware update, decides it.
FAN_STANDS_BELOW_RPM = 100
FAN_STANDS_SECONDS = 120
FAN_WINDOW_SECONDS = 2 * FAN_STANDS_SECONDS


class StopCause(StrEnum):
    """Why the fans stand: speed 0, or without it the most specific cause, in the order listed.

    OWN_EMERGENCY_STOP is one this integration made. EMERGENCY_STOP is any other the unit shows no alarm for: its
    emergency stop circuit or another system's command turned it on.
    """

    SPEED_0 = "speed_0"
    FIRE_RISK_ALARM = "fire_risk_alarm"
    FREEZING_RISK = "freezing_risk"
    OWN_EMERGENCY_STOP = "own_emergency_stop"
    EMERGENCY_STOP = "emergency_stop"
    FAN_FAULT = "fan_fault"
    FAN_PROBLEM = "fan_problem"


ALARM_CAUSES = frozenset({StopCause.FIRE_RISK_ALARM, StopCause.FREEZING_RISK})
"""Causes that protect the building or the unit, whose stop Home Assistant does not release."""

FAN_CAUSES = frozenset({StopCause.FAN_FAULT, StopCause.FAN_PROBLEM})
"""Causes that lie in a fan itself."""


@dataclass(frozen=True, slots=True)
class VentilationState:
    """What the polls up to one show about the fans, which no single poll holds."""

    running: bool = True
    """Whether both fans turn, as far as the unit's register map shows it."""
    stop_cause: StopCause | None = None
    """Why either fan stands; None while both turn, or when a fan stands only because its output is set to 0 %."""
    held_by_alarm: bool = False
    """Whether an alarm keeps the fans stopped, unlike a freeze that is only still named as the cause."""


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
        """When the fans were first seen stopped by speed 0, or None while they are not."""
        self.unexplained_stop: StopCause | None = None
        """Why a fan stands although the speed is not 0, or None while nothing but speed 0 stops them."""
        self.unexplained_since: float | None = None
        """When the fans were first seen standing for the reasons in unexplained_stop, or None."""
        self.own_stop = False
        """Whether this integration made the emergency stop that is on; the coordinator keeps it."""
        self._alarms: frozenset[StopCause] = frozenset()
        self._last_active_alarms: frozenset[StopCause] = frozenset()
        self._fan_since: float | None = None
        self._freezing_since: float | None = None
        self._freezing_last: float | None = None
        self._running = {register: FanReadings() for register in FAN_ROTATION_SPEEDS}
        self._driven = {register: FanReadings() for register in FAN_ROTATION_SPEEDS}

    def update(self, data: AirfiDeviceData, now: float) -> VentilationState:
        """Take in a poll and return what is known about the fans after it."""
        running = self._follow(data, now)
        held_by_alarm = bool(self._alarms)
        cause = StopCause.SPEED_0 if data.stopped_by_speed else self.unexplained_stop
        only_remembered = cause is StopCause.FREEZING_RISK and not held_by_alarm
        return VentilationState(
            running=running, stop_cause=None if running or only_remembered else cause, held_by_alarm=held_by_alarm
        )

    def _follow(self, data: AirfiDeviceData, now: float) -> bool:
        """Follow the stops and the fans' readings, and return whether both fans turn."""
        if data.stopped_by_speed:
            if self.stopped_since is None:
                self.stopped_since = now
            self._clear_unexplained()
            self._freezing_since = self._freezing_last = None
            for fan in (*self._running.values(), *self._driven.values()):
                fan.forget()
            return False
        self.stopped_since = None
        excused = EXTRACT_FAN_ROTATION_SPEED if data.is_on(OVERPRESSURE) else None
        self._follow_unexplained(data, excused, now)
        if data.emergency_stop or any(data.is_on(flag) for flag in STOP_FLAGS):
            for fan in self._running.values():
                fan.forget()
            return False
        standing = [
            fan.stands(None if register == excused else data.value(register), now)
            for register, fan in self._running.items()
        ]
        return not any(standing)

    def _follow_unexplained(self, data: AirfiDeviceData, excused: Register[int] | None, now: float) -> None:
        """Find why the fans stand without speed 0, and since when, keeping the start over a change of cause."""
        standing_since = [
            fan.low_since
            for register, fan in self._driven.items()
            if fan.stands(None if register == excused else self._driven_rotation_speed(data, register), now)
        ]
        freezing = self._freezing_stops(data, now)
        self._follow_alarms(data)
        cause = self._unexplained_cause(data, freezing=freezing, standing=bool(standing_since))
        if data.is_on(FAN_FAULT) or standing_since:
            if self._fan_since is None:
                self._fan_since = min(since for since in (now, *standing_since) if since is not None)
        elif not data.is_on(FREEZING_RISK_ALARM):
            self._fan_since = None
        if cause in FAN_CAUSES and self.unexplained_stop is StopCause.FREEZING_RISK:
            # The fans may have run since the freeze began, so its start is not the fan's.
            self.unexplained_since = self._fan_since
        if cause is None:
            self._clear_unexplained()
            return
        if cause is StopCause.OWN_EMERGENCY_STOP and self.unexplained_stop is not cause:
            self.unexplained_since = now
        else:
            freezing_since = self._freezing_since if cause is StopCause.FREEZING_RISK else None
            starts = (now, *standing_since, freezing_since, self.unexplained_since)
            self.unexplained_since = min(since for since in starts if since is not None)
        self.unexplained_stop = cause

    def _unexplained_cause(self, data: AirfiDeviceData, *, freezing: bool, standing: bool) -> StopCause | None:
        """Return the most specific cause of a stop without speed 0, or None while there is no such stop.

        A freeze that is only remembered, in case the coil freezes again, gives way to what stops a fan now.
        """
        if StopCause.FIRE_RISK_ALARM in self._alarms:
            return StopCause.FIRE_RISK_ALARM
        if StopCause.FREEZING_RISK in self._alarms:
            return StopCause.FREEZING_RISK
        if data.emergency_stop:
            return StopCause.OWN_EMERGENCY_STOP if self.own_stop else StopCause.EMERGENCY_STOP
        if data.is_on(FAN_FAULT):
            return StopCause.FAN_FAULT
        if standing:
            return StopCause.FAN_PROBLEM
        return StopCause.FREEZING_RISK if freezing else None

    def _follow_alarms(self, data: AirfiDeviceData) -> None:
        """Find the alarms that explain an emergency stop.

        With alarm acknowledgement on, the unit keeps the stop after the alarm has ended, so the alarm stays its cause.
        With it off, the stop ends up to a second after the alarm, so the alarm counts for one more poll; a stop that
        lasts longer has another cause.
        """
        active = frozenset(
            cause
            for cause, on in (
                (StopCause.FIRE_RISK_ALARM, data.emergency_stop and data.is_on(FIRE_RISK_ALARM)),
                (StopCause.FREEZING_RISK, data.is_on(FREEZING_RISK_ALARM)),
            )
            if on
        )
        if not data.emergency_stop:
            self._alarms = active
        elif data.is_on(ALARM_ACKNOWLEDGEMENT):
            self._alarms |= active
        else:
            self._alarms = active | self._last_active_alarms
        self._last_active_alarms = active

    def _freezing_stops(self, data: AirfiDeviceData, now: float) -> bool:
        """Return whether the unit's freeze protection stops the fans.

        Stops less than the issue's delay apart count as one, so that a coil that freezes again each time the fans
        start counts like one that stays frozen.
        """
        last = self._freezing_last
        if data.is_on(FREEZING_RISK_ALARM):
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
        if cause in ALARM_CAUSES:
            self._alarms |= {StopCause(cause)}

    def _clear_unexplained(self) -> None:
        """Forget the unexplained stop, which has ended or turned into one by speed 0."""
        self.unexplained_stop = None
        self.unexplained_since = None
        self._fan_since = None
        self._alarms = self._last_active_alarms = frozenset()

    @staticmethod
    def _driven_rotation_speed(data: AirfiDeviceData, register: Register[int]) -> int | None:
        """Return the fan's rotation speed while the unit drives it, or None while its output is 0 % or unknown."""
        if not data.value(FAN_OUTPUTS[register]):
            return None
        return data.value(register)
