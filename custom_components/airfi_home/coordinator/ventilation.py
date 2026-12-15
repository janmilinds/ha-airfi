"""Follow from poll to poll whether both fans turn, and how long they have been stopped by a command."""

from collections import deque

from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData

# Flags the unit sets while it has stopped its fans, or while one of them stands.
INPUT_REGISTER_EMERGENCY_STOP = 17
INPUT_REGISTER_FREEZING_RISK = 18
INPUT_REGISTER_FAN_FAULT = 19
STOP_FLAGS = (INPUT_REGISTER_EMERGENCY_STOP, INPUT_REGISTER_FREEZING_RISK, INPUT_REGISTER_FAN_FAULT)
# The rotation speed of the supply fan and of the extract fan.
FAN_ROTATION_SPEEDS = (21, 22)

# A fan stands when more than half of its readings over FAN_WINDOW_SECONDS are below FAN_STANDS_BELOW_RPM: it has
# stood for over FAN_STANDS_SECONDS, so neither a passing 0 rpm, as after a firmware update, nor a spike decides it.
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

    def update(self, data: AirfiDeviceData, now: float) -> bool:
        """Take in a poll and return whether both fans turn, as far as the unit's register map shows it."""
        if data.stopped_by_command:
            if self.stopped_since is None:
                self.stopped_since = now
            self._readings.clear()
            return False
        self.stopped_since = None
        standing = [self._stands(register, data.input_register(register), now) for register in FAN_ROTATION_SPEEDS]
        return not any(standing) and not any(data.input_register(flag) for flag in STOP_FLAGS)

    def _stands(self, register: int, rotation_speed: int | None, now: float) -> bool:
        """Take in a fan's reading and return whether most of its recent readings are low, once there are enough."""
        if rotation_speed is None:
            self._readings.pop(register, None)
            return False
        readings = self._readings.setdefault(register, deque())
        readings.append((now, rotation_speed))
        # The newest reading from before the window stays, so that sparse polls still give two readings to judge by.
        while len(readings) > 1 and readings[1][0] <= now - FAN_WINDOW_SECONDS:
            readings.popleft()
        if now - readings[0][0] < FAN_STANDS_SECONDS:
            return False
        low = sum(reading < FAN_STANDS_BELOW_RPM for _, reading in readings)
        return 2 * low > len(readings)
