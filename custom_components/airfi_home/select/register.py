"""Selects whose options are the values of one holding register."""

from dataclasses import dataclass

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription, RegisterType
from homeassistant.components.select import SelectEntity, SelectEntityDescription


@dataclass(frozen=True, kw_only=True)
class AirfiSelectEntityDescription(SelectEntityDescription, AirfiRegisterDescription[str]):
    """Select description backed by one holding register, with each option the number to write, as text."""

    register_type: RegisterType = RegisterType.HOLDING


class AirfiRegisterSelect(SelectEntity, AirfiEntity):
    """Select writing the chosen option to its register, and showing it until the unit reports the new value."""

    entity_description: AirfiSelectEntityDescription
    _optimistic_option: str | None = None

    @property
    def current_option(self) -> str | None:
        """Return the option the register's value stands for."""
        if self._optimistic_option is not None:
            return self._optimistic_option
        return self.entity_description.value(self.coordinator.data)

    def _handle_coordinator_update(self) -> None:
        """Clear the optimistic option when real data arrives from the coordinator."""
        self._optimistic_option = None
        super()._handle_coordinator_update()

    async def async_select_option(self, option: str) -> None:
        """Write the chosen option."""
        await self.coordinator.async_set_holding_register(self.entity_description.address, int(option))
        self._optimistic_option = option
        self.async_write_ha_state()
        await self.coordinator.async_request_refresh()
