"""Selects whose options are the values of one holding register."""

from dataclasses import dataclass

from custom_components.airfi_home.entity import AirfiEntity
from custom_components.airfi_home.entity_utils.registers import AirfiRegisterDescription
from homeassistant.components.select import SelectEntity, SelectEntityDescription


@dataclass(frozen=True, kw_only=True)
class AirfiSelectEntityDescription(SelectEntityDescription, AirfiRegisterDescription[str]):
    """Select description backed by one holding register, with each option the number to write, as text."""


class AirfiRegisterSelect(SelectEntity, AirfiEntity):
    """Select showing one holding register as an option and writing the chosen one."""

    entity_description: AirfiSelectEntityDescription

    @property
    def current_option(self) -> str | None:
        """Return the option the register's value stands for."""
        return self.entity_description.value(self.coordinator.data)

    async def async_select_option(self, option: str) -> None:
        """Write the chosen option."""
        await self.coordinator.async_write(self.entity_description.register, int(option))
        await self.coordinator.async_request_refresh()
