"""Follow from poll to poll whether both fans turn, and how long they have been stopped by a command."""

from collections import deque

from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData

# Flags the unit sets while it has stopped its fans, or while one of them stands.
INPUT_REGISTER_EMERGENCY_STOP = 17
INPUT_REGISTER_FREEZING_RISK = 18
INPUT_REGISTER_FAN_FAULT = 19
STOP_FLAGS = (INPUT_REGISTER_EMERGENCY_STOP, INPUT_REGISTER_FREEZING_RISK, INPUT_REGISTER_FAN_FAULT)
# The fireplace function, which can set the extract fan to 0 % on purpose.
INPUT_REGISTER_OVERPRESSURE = 15
INPUT_REGISTER_SUPPLY_FAN_ROTATION = 21
INPUT_REGISTER_EXTRACT_FAN_ROTATION = 22
FAN_ROTATION_SPEEDS = (INPUT_REGISTER_SUPPLY_FAN_ROTATION, INPUT_REGISTER_EXTRACT_FAN_ROTATION)

# A fan stands when more than half of its readings over FAN_WINDOW_SECONDS are below FAN_STANDS_BELOW_RPM, and it first
# read low at least FAN_STANDS_SECONDS ago: neither a spike nor a passing 0 rpm, as after a firmware update, decides it.
FAN_STANDS_BELOW_RPM = 100
FAN_STANDS_SECONDS = 120
FAN_WINDOW_SECONDS = 2 * FAN_STANDS_SECONDS


class VentilationMonitor:
    """Separates a lasting stop from a passing reading by time, so that a missed poll does not start the count again."""

    def __init__(self) -> None:
        """Start with no fan standing and no stop."""
        self.stopped_since: float | None = None
        """When the fans were first seen stopped by a command, or None while no command stops them."""
        self._readings: dict[int, deque[tuple[float, int]]] = {}
        self._low_since: dict[int, float] = {}

    def update(self, data: AirfiDeviceData, now: float) -> bool:
        """Take in a poll and return whether both fans turn, as far as the unit's register map shows it."""
        if data.stopped_by_command:
            if self.stopped_since is None:
                self.stopped_since = now
            self._forget_readings()
            return False
        self.stopped_since = None
        if any(data.input_register(flag) for flag in STOP_FLAGS):
            self._forget_readings()
            return False
        excused = INPUT_REGISTER_EXTRACT_FAN_ROTATION if data.input_register(INPUT_REGISTER_OVERPRESSURE) else None
        standing = [
            self._stands(register, None if register == excused else data.input_register(register), now)
            for register in FAN_ROTATION_SPEEDS
        ]
        return not any(standing)

    def _forget_readings(self) -> None:
        """Start the count again, as a stopped fan is meant to read low."""
        self._readings.clear()
        self._low_since.clear()

    def _stands(self, register: int, rotation_speed: int | None, now: float) -> bool:
        """Take in a fan's reading, None when it has none to judge, and return whether it has read low for long."""
        if rotation_speed is None:
            self._readings.pop(register, None)
            self._low_since.pop(register, None)
            return False
        low_reading = rotation_speed < FAN_STANDS_BELOW_RPM
        if low_reading:
            self._low_since.setdefault(register, now)
        readings = self._readings.setdefault(register, deque())
        readings.append((now, rotation_speed))
        # The newest reading from before the window stays, so that sparse polls still give two readings to judge by.
        while len(readings) > 1 and readings[1][0] <= now - FAN_WINDOW_SECONDS:
            readings.popleft()
        low = sum(reading < FAN_STANDS_BELOW_RPM for _, reading in readings)
        if 2 * low <= len(readings) and not low_reading:
            self._low_since.pop(register, None)
        low_since = self._low_since.get(register)
        return 2 * low > len(readings) and low_since is not None and now - low_since >= FAN_STANDS_SECONDS
