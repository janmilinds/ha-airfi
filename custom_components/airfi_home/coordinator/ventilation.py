"""Follow from poll to poll whether both fans turn, and how long they have been stopped by a command."""

from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData

# Flags the unit sets while it has stopped its fans, or while one of them stands.
INPUT_REGISTER_EMERGENCY_STOP = 17
INPUT_REGISTER_FREEZING_RISK = 18
INPUT_REGISTER_FAN_FAULT = 19
STOP_FLAGS = (INPUT_REGISTER_EMERGENCY_STOP, INPUT_REGISTER_FREEZING_RISK, INPUT_REGISTER_FAN_FAULT)
# The output and rotation speed of each fan: supply, then extract.
FAN_READINGS = ((12, 21), (11, 22))

FAN_STANDS_BELOW_RPM = 100
# One reading is never enough: right after a firmware update, a unit can report 0 rpm while its fans turn.
FAN_STANDS_SECONDS = 120


class VentilationMonitor:
    """Separates a lasting stop from a passing reading by time, so that a missed poll does not start the count again."""

    def __init__(self) -> None:
        """Start with no fan standing and no stop."""
        self.stopped_since: float | None = None
        """When the fans were first seen stopped by a command, or None while no command stops them."""
        self._standing_since: dict[int, float] = {}

    def update(self, data: AirfiDeviceData, now: float) -> bool:
        """Take in a poll and return whether both fans turn, as far as the unit's register map shows it."""
        if data.stopped_by_command:
            if self.stopped_since is None:
                self.stopped_since = now
            self._standing_since.clear()
            return False
        self.stopped_since = None
        for output_register, rotation_speed_register in FAN_READINGS:
            rotation_speed = data.input_register(rotation_speed_register)
            if (
                rotation_speed is not None
                and rotation_speed < FAN_STANDS_BELOW_RPM
                and data.input_register(output_register)
            ):
                self._standing_since.setdefault(rotation_speed_register, now)
            else:
                self._standing_since.pop(rotation_speed_register, None)
        if any(data.input_register(flag) for flag in STOP_FLAGS):
            return False
        return all(now - since < FAN_STANDS_SECONDS for since in self._standing_since.values())
