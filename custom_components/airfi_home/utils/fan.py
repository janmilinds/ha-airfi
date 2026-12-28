"""Fan speeds and forced control values for Airfi."""

SPEED_RANGE = (1, 5)
"""The lowest and highest ventilation speed the fans run at."""

DEFAULT_SPEED = 3
"""The speed offered for starting stopped fans."""

FORCED_CONTROL_OFF = 0
FORCED_CONTROL_STOP = 1

RELEASE_CHECK_DELAY_SECONDS = 2
"""The unit turns a released emergency stop on again within a second while its cause remains (software 4.3.3)."""
