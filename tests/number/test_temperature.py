"""Test the temperature settings of an Airfi unit."""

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
from homeassistant.const import (
    ATTR_ENTITY_ID,
    ATTR_UNIT_OF_MEASUREMENT,
    STATE_UNKNOWN,
    EntityCategory,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

SUPPLY_AIR = "supply_air_temperature_setting"
AWAY_MODE = "supply_air_away_temperature_setting"
SUPPLY_AIR_MINIMUM = "supply_air_minimum_temperature_setting"


@pytest.mark.integration
@pytest.mark.parametrize(
    ("model_name", "key", "lowest", "highest"),
    [
        pytest.param("Model 60 L", SUPPLY_AIR, 5, 26, id="supply air"),
        pytest.param("Model 250 L Water", SUPPLY_AIR, 13, 26, id="supply air, water coil"),
        pytest.param("Model 60 L", AWAY_MODE, 5, 26, id="away mode"),
        pytest.param("Model 250 L Water", AWAY_MODE, 5, 26, id="away mode, water coil"),
        pytest.param("Model 60 L", SUPPLY_AIR_MINIMUM, 10, 25, id="minimum"),
        pytest.param("Model 250 L Water", SUPPLY_AIR_MINIMUM, 10, 25, id="minimum, water coil"),
    ],
)
@pytest.mark.usefixtures("init_integration")
async def test_setting_offers_the_range_the_unit_accepts(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    entity_id_of: Callable[[str, str], str],
    key: str,
    lowest: float,
    highest: float,
) -> None:
    """Each setting takes whole degrees; only the supply air's lowest value depends on the water coil."""
    entity_id = entity_id_of(NUMBER_DOMAIN, key)

    registry_entry = entity_registry.async_get(entity_id)
    assert registry_entry is not None
    assert registry_entry.entity_category is EntityCategory.CONFIG
    state = hass.states.get(entity_id)
    assert state is not None
    assert (state.attributes[ATTR_MIN], state.attributes[ATTR_MAX], state.attributes[ATTR_STEP]) == (lowest, highest, 1)
    assert state.attributes[ATTR_UNIT_OF_MEASUREMENT] == UnitOfTemperature.CELSIUS


@pytest.mark.integration
@pytest.mark.parametrize(
    ("key", "address", "raw", "shown", "new_value", "written"),
    [
        pytest.param(SUPPLY_AIR, 5, 200, 20.0, 12, 120, id="supply air"),
        pytest.param(SUPPLY_AIR, 5, 185, 18.5, 18, 180, id="supply air, tenths"),
        pytest.param(AWAY_MODE, 52, 170, 17.0, 12, 120, id="away mode"),
        pytest.param(SUPPLY_AIR_MINIMUM, 50, 14, 14.0, 16, 16, id="minimum, not scaled"),
    ],
)
@pytest.mark.usefixtures("writes_reach_unit")
async def test_setting_reads_and_writes_only_its_own_register(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    set_up_with_holding_registers: Callable[[dict[int, int]], Coroutine[None, None, None]],
    entity_id_of: Callable[[str, str], str],
    key: str,
    address: int,
    raw: int,
    shown: float,
    new_value: float,
    written: int,
) -> None:
    """A setting shows its register, and a new value is written there alone and read back from the unit."""
    await set_up_with_holding_registers({address: raw})
    entity_id = entity_id_of(NUMBER_DOMAIN, key)
    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == shown

    await hass.services.async_call(
        NUMBER_DOMAIN, SERVICE_SET_VALUE, {ATTR_ENTITY_ID: entity_id, ATTR_VALUE: new_value}, blocking=True
    )

    mock_api.write_holding_register.assert_awaited_once_with(address, written)
    state = hass.states.get(entity_id)
    assert state is not None
    assert float(state.state) == new_value


@pytest.mark.integration
@pytest.mark.usefixtures("init_integration")
async def test_setting_is_unknown_when_the_unit_leaves_the_register_out(
    hass: HomeAssistant,
    mock_api: SimpleNamespace,
    poll_unit: Callable[[], Coroutine[None, None, None]],
    entity_id_of: Callable[[str, str], str],
) -> None:
    """A poll that ends before register 5 leaves the supply air temperature setting unknown, not unavailable."""
    mock_api.get_data.return_value["holding_registers"] = [0] * 4
    await poll_unit()

    state = hass.states.get(entity_id_of(NUMBER_DOMAIN, SUPPLY_AIR))
    assert state is not None
    assert state.state == STATE_UNKNOWN
