"""The boost timer: choosing a time starts, extends or stops a boost, and the state is the remaining time."""

from custom_components.airfi_home.api.registers import BOOST_TIME

from .register import AirfiSelectEntityDescription

BOOST_DURATIONS_MINUTES = (30, 60, 90, 120)
"""The boost durations Airfi offers."""
BOOST_OFF = "0"
OPTIONS: list[str] = [BOOST_OFF, *(str(minutes) for minutes in BOOST_DURATIONS_MINUTES)]


def option_for_remaining(minutes: int) -> str:
    """Return the shortest option that covers the remaining boost time."""
    if minutes <= 0:
        return BOOST_OFF
    return str(
        next((duration for duration in BOOST_DURATIONS_MINUTES if minutes <= duration), BOOST_DURATIONS_MINUTES[-1])
    )


ENTITY_DESCRIPTIONS: tuple[AirfiSelectEntityDescription, ...] = (
    AirfiSelectEntityDescription(
        key="boost_timer",
        translation_key="boost_timer",
        register=BOOST_TIME,
        value_fn=option_for_remaining,
        options=OPTIONS,
    ),
)
