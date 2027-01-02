"""Fan speeds, and the unit's delay after a released emergency stop."""

SPEED_RANGE = (1, 5)
"""The lowest and highest ventilation speed the fans run at."""

AWAY_MODE_SPEED = 1
"""The speed the unit runs at and reports in away mode, whatever speed it returns to afterwards."""

DEFAULT_SPEED = 3
"""The speed offered for starting stopped fans."""

RELEASE_CHECK_DELAY_SECONDS = 2
"""The unit turns a released emergency stop on again within a second while its cause remains (software 4.3.3)."""
