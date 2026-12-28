"""Test the heat recovery bypass settings of an Airfi unit."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace

import pytest

from homeassistant.components.number import (
    ATTR_MAX,
    ATTR_MIN,
    ATTR_STEP,
    ATTR_VALUE,
    DOMAIN as NUMBER_DOMAIN,
    SERVICE_SET_VALUE,
)
from homeassistant.const import ATTR_ENTITY_ID, ATTR_UNIT_OF_MEASUREMENT, EntityCategory, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

EXTRACT_AIR_THRESHOLD = "bypass_extract_air_threshold"
OUTDOOR_AIR_THRESHOLD = "bypass_outdoor_air_threshold"
ADJUSTMENT_DELAY = "bypass_adjustment_delay"
CELSIUS = UnitOfTemperature.CELSIUS
MINUTES = UnitOfTime.MINUTES


@pytest.mark.integration
@pytest.mark.parametrize(
    ("model_name", "key", "lowest", "highest", "unit"),
    [
        pytest.param("Model 60 L", EXTRACT_AIR_THRESHOLD, 15, 30, CELSIUS, id="extract air"),
        pytest.param("Model 250 L Water", EXTRACT_AIR_THRESHOLD, 15, 30, CELSIUS, id="extract air, water coil"),
        pytest.param("Model 60 L", OUTDOOR_AIR_THRESHOLD, 1, 30, CELSIUS, id="outdoor air"),
        pytest.param("Model 250 L Water", OUTDOOR_AIR_THRESHOLD, 9, 30, CELSIUS, id="outdoor air, water coil"),
        pytest.param("Model 60 L", ADJUSTMENT_DELAY, 5, 30, MINUTES, id="delay"),
        pytest.param("Model 250 L Water", ADJUSTMENT_DELAY, 5, 30, MINUTES, id="delay, water coil"),
    ],
)
@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_setting_offers_the_range_the_unit_accepts(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    entity_id_of: Callable[[str, str], str],
    key: str,
    lowest: float,
    highest: float,
    unit: str,
) -> None:
    """Each setting takes whole degrees or minutes; only the outdoor air's lowest value depends on the water coil."""
    entity_id = entity_id_of(NUMBER_DOMAIN, key)

    registry_entry = entity_registry.async_get(entity_id)
    assert registry_entry is not None
    assert registry_entry.entity_category is EntityCategory.CONFIG
    state = hass.states.get(entity_id)
    assert state is not None
    assert (state.attributes[ATTR_MIN], state.attributes[ATTR_MAX], state.attributes[ATTR_STEP]) == (lowest, highest, 1)
    assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == unit


@pytest.mark.integration
@pytest.mark.parametrize(
    ("key", "disabled_by"),
    [
        pytest.param(EXTRACT_AIR_THRESHOLD, None, id="extract air"),
        pytest.param(OUTDOOR_AIR_THRESHOLD, None, id="outdoor air"),
        pytest.param(ADJUSTMENT_DELAY, er.RegistryEntryDisabler.INTEGRATION, id="delay"),
    ],
)
@pytest.mark.usefixtures("init_integration")
async def test_only_the_adjustment_delay_is_disabled_by_default(
    entity_registry: er.EntityRegistry,
    entity_id_of: Callable[[str, str], str],
    key: str,
    disabled_by: er.RegistryEntryDisabler | None,
) -> None:
    """The adjustment delay is rarely changed, so it starts disabled; the thresholds start enabled."""
    registry_entry = entity_registry.async_get(entity_id_of(NUMBER_DOMAIN, key))

    assert registry_entry is not None
    assert registry_entry.disabled_by is disabled_by


@pytest.mark.integration
@pytest.mark.parametrize(
    ("key", "address", "raw", "new_value"),
    [
        pytest.param(EXTRACT_AIR_THRESHOLD, 47, 22, 24, id="extract air"),
        pytest.param(OUTDOOR_AIR_THRESHOLD, 48, 9, 5, id="outdoor air"),
        pytest.param(ADJUSTMENT_DELAY, 49, 5, 10, id="delay"),
    ],
)
@pytest.mark.usefixtures("entity_registry_enabled_by_default", "writes_reach_unit")
async def test_setting_reads_and_writes_its_register_unscaled(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    set_up_with_holding_registers: Callable[[dict[int, int]], Coroutine[None, None, None]],
    entity_id_of: Callable[[str, str], str],
    key: str,
    address: int,
    raw: int,
    new_value: int,
) -> None:
    """A setting shows its register as it is, and a new value is written there and read back from the unit."""
    await set_up_with_holding_registers({address: raw})
    entity_id = entity_id_of(NUMBER_DOMAIN, key)
    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == raw

    await hass.services.async_call(
        NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: new_value}, blocking=True
    )

    mock_api.write_holding_register.assert_awaited_once_with(address, new_value)
    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == new_value
