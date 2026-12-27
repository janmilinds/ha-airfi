"""Fan entity for Airfi air handling unit."""

import math
from typing import TYPE_CHECKING, Any, NamedTuple

from custom_components.airfi_home.api.registers import AWAY_MODE, FAN_SPEED, Register
from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.utils.fan import DEFAULT_SPEED, SPEED_RANGE
from homeassistant.components.fan import FanEntity, FanEntityDescription, FanEntityFeature
from homeassistant.core import callback
from homeassistant.util.percentage import percentage_to_ranged_value, ranged_value_to_percentage

if TYPE_CHECKING:
    from custom_components.airfi_home.coordinator import AirfiDataUpdateCoordinator

ATTR_OPERATING_MODE = "operating_mode"
OPERATING_MODE_AWAY = "away"
OPERATING_MODE_HOME = "home"
OPERATING_MODE_STOPPED = "stopped"


class _Request(NamedTuple):
    """The state a command requests: away mode, and a speed or None to keep the unit's."""

    away: bool
    speed: int | None


ENTITY_DESCRIPTIONS: tuple[FanEntityDescription, ...] = (
    FanEntityDescription(
        key="fan",
        translation_key="fan",
    ),
)


class AirfiFan(FanEntity, AirfiEntity):
    """Fan entity combining on/off state and speed control.

    At-home/away mode controls power: AWAY_MODE on reduces to minimum speed, off restores the
    previous speed. Speed is independently controlled through FAN_SPEED (device values 1-5 map
    to HA percentages 20-100).

    Speed 0, written by the stop button or another Modbus client, also shows as off; turning on then restarts the fans
    at DEFAULT_SPEED. Turning off always means away mode and never stops the fans, and writes nothing while a command
    keeps them stopped: away mode would start them at speed 1.

    The operating_mode attribute shows whether away mode or a stop holds: speed 0 or the unit's forced emergency stop.

    A command shows its state at once, rounded to the unit's speed step, and writes only the registers whose value the
    unit does not have yet. What the unit has is the value last written, until a poll that started after that write
    reports it: an earlier poll can still have read the old value. PARALLEL_UPDATES = 1 runs the commands one at a time
    in the order they arrive, so a burst of them, such as a dragged slider, ends at the last one.
    """

    _attr_supported_features = FanEntityFeature.SET_SPEED | FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF
    _attr_speed_count = 5  # Device supports 5 speed levels

    def __init__(
        self,
        coordinator: AirfiDataUpdateCoordinator,
        entity_description: FanEntityDescription,
    ) -> None:
        """Initialize with no command under way and nothing written."""
        super().__init__(coordinator, entity_description)
        self._requested: _Request | None = None
        self._written_away: bool | None = None
        self._written_speed: int | None = None
        self._written_after = 0

    @property
    def _unit_away(self) -> bool | None:
        """Return whether the unit is in away mode: the value last written, or else the last poll's."""
        return self.coordinator.data.value(AWAY_MODE) if self._written_away is None else self._written_away

    @property
    def _unit_speed(self) -> int | None:
        """Return the unit's speed: the value last written, or else the last poll's."""
        return self.coordinator.data.value(FAN_SPEED) if self._written_speed is None else self._written_speed

    @property
    def _stopped_by_speed(self) -> bool:
        """Return whether the fans are stopped by speed 0, as written or else as polled."""
        return self._unit_speed == 0

    @property
    def is_on(self) -> bool | None:
        """Return true if fan is in at-home mode (on) and not stopped by speed 0.

        AWAY_MODE off is at home (on), on is away (off).
        """
        if self._requested is not None:
            return not self._requested.away
        if self._stopped_by_speed:
            return False
        away = self._unit_away
        return None if away is None else not away

    @property
    def icon(self) -> str | None:
        """Return the stopped fan icon while speed 0 holds, as off also means away mode; otherwise icons.json's."""
        if self._requested is None and self._stopped_by_speed:
            return "mdi:fan-off"
        return None

    @property
    def _stopped(self) -> bool:
        """Return whether a command keeps the fans stopped: speed 0, or the unit's forced emergency stop."""
        return self.coordinator.data.forced_stop or (self.is_on is False and self._stopped_by_speed)

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        """Return the operating mode: home, away, or stopped, which wins over both; None while is_on is."""
        is_on = self.is_on
        if self._stopped:
            mode: str | None = OPERATING_MODE_STOPPED
        elif is_on is None:
            mode = None
        else:
            mode = OPERATING_MODE_HOME if is_on else OPERATING_MODE_AWAY
        return {ATTR_OPERATING_MODE: mode}

    @property
    def percentage(self) -> int | None:
        """Return the current fan speed as a percentage (20-100).

        Maps device values 1-5 to HA percentages 20-100 (step 20).
        """
        if self.is_on is False:
            return 0
        speed = self._unit_speed
        if self._requested is not None and self._requested.speed is not None:
            speed = self._requested.speed
        return None if speed is None else ranged_value_to_percentage(SPEED_RANGE, speed)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Let the poll's values replace the written ones, once it read the unit after the last write."""
        if self.coordinator.data.writes_before >= self._written_after:
            self._written_away = None
            self._written_speed = None
        super()._handle_coordinator_update()

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on (end away mode), and restart stopped fans at DEFAULT_SPEED."""
        if percentage:
            await self.async_set_percentage(percentage)
            return
        await self._async_request(_Request(away=False, speed=DEFAULT_SPEED if self._stopped_by_speed else None))

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off (start away mode), unless a command keeps the fans stopped."""
        if self._stopped:
            return
        await self._async_request(_Request(away=True, speed=None))

    async def async_set_percentage(self, percentage: int) -> None:
        """Set fan speed percentage (20-100, maps to device 1-5)."""
        if percentage == 0:
            await self.async_turn_off()
            return
        speed = math.ceil(percentage_to_ranged_value(SPEED_RANGE, percentage))
        await self._async_request(_Request(away=False, speed=speed))

    async def _async_request(self, requested: _Request) -> None:
        """Show the requested state, write away mode and the speed where the unit has another value, then read it.

        A command the unit already matches writes nothing. The unit is read again after any write that reached it,
        also when a later one failed.
        """
        write_away = requested.away != self._unit_away
        speed = None if requested.speed == self._unit_speed else requested.speed
        if not write_away and speed is None:
            return
        self._requested = requested
        self.async_write_ha_state()
        written_after = self._written_after
        try:
            if write_away:
                await self._async_write(AWAY_MODE, requested.away)
                self._written_away = requested.away
            if speed is not None:
                await self._async_write(FAN_SPEED, speed)
                self._written_speed = speed
        finally:
            self._requested = None
            self.async_write_ha_state()
            if self._written_after != written_after:
                await self.coordinator.async_request_refresh()

    async def _async_write[ValueT](self, register: Register[ValueT], value: ValueT) -> None:
        """Write the register, and note how many writes the coordinator has completed with it."""
        await self.coordinator.async_write(register, value)
        self._written_after = self.coordinator.writes_completed
