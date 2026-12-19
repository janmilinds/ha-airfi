"""Test which register entities are created and enabled."""

from collections.abc import Callable, Coroutine
from dataclasses import replace
from unittest.mock import MagicMock

import pytest

from custom_components.airfi_home.api.registers import CARBON_DIOXIDE
from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.coordinator.data_processing import AirfiDeviceData
from custom_components.airfi_home.entity_utils.registers import async_add_register_entities
from custom_components.airfi_home.switch.functions import ENTITY_DESCRIPTIONS as SWITCH_DESCRIPTIONS
from homeassistant.const import Platform
from homeassistant.helpers import entity_registry as er

INTEGRATION = er.RegistryEntryDisabler.INTEGRATION
CARBON_DIOXIDE_ENTITIES = (
    ("sensor", "carbon_dioxide"),
    ("switch", "carbon_dioxide_boost"),
    ("number", "carbon_dioxide_boost_limit"),
)


def _carbon_dioxide_entities(entity_registry: er.EntityRegistry) -> list[er.RegistryEntry]:
    entries = []
    for platform, key in CARBON_DIOXIDE_ENTITIES:
        entity_id = entity_registry.async_get_entity_id(platform, DOMAIN, f"12345678_{key}")
        assert entity_id is not None
        entries.append(entity_registry.entities[entity_id])
    return entries


def _disabled_by(entity_registry: er.EntityRegistry) -> list[er.RegistryEntryDisabler | None]:
    return [entry.disabled_by for entry in _carbon_dioxide_entities(entity_registry)]


@pytest.mark.integration
@pytest.mark.parametrize(
    ("carbon_dioxide_reading", "disabled_by"),
    [pytest.param(612, None, id="with-sensor"), pytest.param(0, INTEGRATION, id="without-sensor")],
)
@pytest.mark.usefixtures("init_map_3_4_integration")
async def test_carbon_dioxide_entities_enabled_only_with_a_reading(
    entity_registry: er.EntityRegistry, disabled_by: er.RegistryEntryDisabler | None
) -> None:
    """A unit reading 0 at setup has no carbon dioxide sensor, so its CO2 entities exist but start disabled."""
    assert _disabled_by(entity_registry) == [disabled_by] * 3


@pytest.mark.integration
async def test_carbon_dioxide_entities_enabled_once_the_sensor_reads(
    entity_registry: er.EntityRegistry,
    report_input_register: Callable[[int, int], Coroutine[None, None, None]],
) -> None:
    """A reading that appears later, as from a sensor fitted afterwards, enables them, and a 0 again leaves them."""
    assert _disabled_by(entity_registry) == [INTEGRATION] * 3

    await report_input_register(CARBON_DIOXIDE.address, 650)
    assert _disabled_by(entity_registry) == [None] * 3

    await report_input_register(CARBON_DIOXIDE.address, 0)
    assert _disabled_by(entity_registry) == [None] * 3


@pytest.mark.integration
@pytest.mark.parametrize(("platform", "key"), CARBON_DIOXIDE_ENTITIES)
@pytest.mark.usefixtures("init_map_2_9_integration")
async def test_carbon_dioxide_entities_not_created_before_map_3_4(
    entity_registry: er.EntityRegistry, platform: str, key: str
) -> None:
    """Map 2.9 reports 4x60 and 4x61 but no 3x50, and the CO2 boost is no use without the reading."""
    assert entity_registry.async_get_entity_id(platform, DOMAIN, f"12345678_{key}") is None


@pytest.mark.unit
def test_description_disabled_by_default_stays_disabled_with_a_reading() -> None:
    """A description disabled by default keeps its default even while the sensor it needs reads."""
    carbon_dioxide_boost = next(desc for desc in SWITCH_DESCRIPTIONS if desc.key == "carbon_dioxide_boost")
    description = replace(carbon_dioxide_boost, entity_registry_enabled_default=False)
    coordinator = MagicMock()
    coordinator.data = AirfiDeviceData(
        firmware_version="4.3.3",
        modbus_register_version="3.4.0",
        holding_registers=[0] * 68,
        input_registers=[*[0] * 49, 650],
    )
    async_add_entities = MagicMock()

    async_add_register_entities(coordinator, async_add_entities, Platform.SWITCH, lambda _, desc: desc, [description])

    assert list(async_add_entities.call_args_list[0].args[0]) == [description]
    assert len(async_add_entities.call_args_list) == 1
