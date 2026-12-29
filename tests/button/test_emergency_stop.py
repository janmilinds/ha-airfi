"""Test the buttons that turn the unit's emergency stop on and release it."""

from collections.abc import Callable, Coroutine
from types import SimpleNamespace
from typing import Any
from unittest.mock import call

import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.airfi_home.api import AirfiApiClientConnectionError
from custom_components.airfi_home.api.registers import (
    AWAY_MODE,
    EMERGENCY_STOP,
    FAN_SPEED,
    FIRE_RISK_ALARM,
    FORCED_CONTROL,
    FREEZING_RISK_ALARM,
    Register,
)
from custom_components.airfi_home.const import DOMAIN
from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN, SERVICE_PRESS
from homeassistant.const import ATTR_ENTITY_ID, STATE_OFF, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

pytestmark = pytest.mark.integration

ACTIVATE = "activate_emergency_stop"
RELEASE = "release_emergency_stop"


class Unit:
    """A unit whose emergency stop follows the writes, unless something else holds it."""

    def __init__(self, mock_api: SimpleNamespace) -> None:
        """Answer the patched client's reads and writes."""
        self.api = mock_api
        self.inputs: list[int] = mock_api.get_data.return_value["input_registers"]
        self.holdings: list[int] = mock_api.get_data.return_value["holding_registers"]
        self.held = False
        self.holdings[FAN_SPEED.address - 1] = 3
        mock_api.write_holding_register.side_effect = self.write

    async def write(self, address: int, value: int) -> None:
        """Take a write as the unit does: releasing the stop also ends away mode."""
        if address == FORCED_CONTROL.address:
            self.stop(on=value == 1 or self.held)
            if value == 0:
                self.holdings[AWAY_MODE.address - 1] = 0
        else:
            self.holdings[address - 1] = value

    def stop(self, *, on: bool) -> None:
        """Turn the stop on or off in every register that shows it."""
        self.inputs[EMERGENCY_STOP.address - 1] = self.holdings[FORCED_CONTROL.address - 1] = int(on)
        self.holdings[FAN_SPEED.address - 1] = 0 if on else 3


@pytest.fixture
def unit(mock_api: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> Unit:
    """Return the unit, and check a release without the wait."""
    monkeypatch.setattr("custom_components.airfi_home.button.release.RELEASE_CHECK_DELAY_SECONDS", 0)
    return Unit(mock_api)


async def _press(hass: HomeAssistant, key: str) -> None:
    entity_id = er.async_get(hass).async_get_entity_id(BUTTON_DOMAIN, DOMAIN, f"12345678_{key}")
    assert entity_id is not None
    await hass.services.async_call(BUTTON_DOMAIN, SERVICE_PRESS, {ATTR_ENTITY_ID: entity_id}, blocking=True)


@pytest.mark.usefixtures("init_integration")
@pytest.mark.parametrize("key", [ACTIVATE, RELEASE])
async def test_buttons_are_disabled_settings_out_of_voice_assistants_and_homekit(
    entity_registry: er.EntityRegistry, entity_id_of: Callable[[str, str], str], key: str
) -> None:
    """A control that stops the ventilation has to be enabled by hand, and its category keeps it to settings."""
    registered = entity_registry.async_get(entity_id_of(BUTTON_DOMAIN, key))

    assert registered is not None
    assert registered.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert registered.entity_category is EntityCategory.CONFIG


@pytest.mark.parametrize(
    ("activate", "release", "expected"),
    [
        pytest.param(None, er.RegistryEntryDisabler.INTEGRATION, None, id="follows the stop"),
        pytest.param(
            None, er.RegistryEntryDisabler.USER, er.RegistryEntryDisabler.USER, id="stays as the user disabled it"
        ),
        pytest.param(er.RegistryEntryDisabler.USER, None, None, id="stays when the stop is disabled"),
        pytest.param(
            er.RegistryEntryDisabler.INTEGRATION,
            er.RegistryEntryDisabler.INTEGRATION,
            er.RegistryEntryDisabler.INTEGRATION,
            id="neither is in use",
        ),
    ],
)
async def test_enabling_the_stop_enables_its_release(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    init_integration: MockConfigEntry,
    entity_id_of: Callable[[str, str], str],
    activate: er.RegistryEntryDisabler | None,
    release: er.RegistryEntryDisabler | None,
    expected: er.RegistryEntryDisabler | None,
) -> None:
    """Whoever can stop the ventilation can start it again; only the user's own choice keeps the release away."""
    entity_ids: dict[str, str] = {}
    for key, disabled_by in ((ACTIVATE, activate), (RELEASE, release)):
        entity_ids[key] = entity_id_of(BUTTON_DOMAIN, key)
        entity_registry.async_update_entity(entity_ids[key], disabled_by=disabled_by)

    await hass.config_entries.async_reload(init_integration.entry_id)
    await hass.async_block_till_done()

    registered = entity_registry.async_get(entity_ids[RELEASE])
    assert registered is not None
    assert registered.disabled_by is expected
    assert (hass.states.get(entity_ids[RELEASE]) is not None) is (expected is None)


async def test_release_is_enabled_by_the_next_poll_also_when_new_entities_are_turned_off(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    init_integration: MockConfigEntry,
    entity_id_of: Callable[[str, str], str],
    poll_unit: Callable[[], Coroutine[None, None, None]],
) -> None:
    """The user chose the stop, and must not be left without its release."""
    hass.config_entries.async_update_entry(init_integration, pref_disable_new_entities=True)
    entity_registry.async_update_entity(entity_id_of(BUTTON_DOMAIN, ACTIVATE), disabled_by=None)

    await poll_unit()

    registered = entity_registry.async_get(entity_id_of(BUTTON_DOMAIN, RELEASE))
    assert registered is not None
    assert registered.disabled_by is None


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_activate_turns_the_stop_on_and_reads_the_unit(hass: HomeAssistant, unit: Unit) -> None:
    """The fans are shown as stopped as soon as the press returns."""
    reads = unit.api.get_data.await_count

    await _press(hass, ACTIVATE)

    unit.api.write_holding_register.assert_awaited_once_with(FORCED_CONTROL.address, 1)
    assert unit.api.get_data.await_count > reads


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_failed_activation_raises_a_translated_error(hass: HomeAssistant, unit: Unit) -> None:
    """A stop the unit did not receive tells the user so."""
    unit.api.write_holding_register.side_effect = AirfiApiClientConnectionError("gone")

    with pytest.raises(HomeAssistantError) as error:
        await _press(hass, ACTIVATE)

    assert error.value.translation_key == "write_failed_unreachable"


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
@pytest.mark.parametrize(
    ("away", "writes"),
    [
        pytest.param(0, [call(2, 0)], id="at home"),
        pytest.param(1, [call(2, 0), call(12, 1)], id="away"),
    ],
)
async def test_release_returns_the_unit_to_the_mode_it_had(
    hass: HomeAssistant, unit: Unit, away: int, writes: list[Any]
) -> None:
    """The release ends away mode in the unit, so it is turned on again."""
    unit.holdings[AWAY_MODE.address - 1] = away
    unit.stop(on=True)

    await _press(hass, RELEASE)

    assert unit.api.write_holding_register.await_args_list == writes
    assert unit.holdings[AWAY_MODE.address - 1] == away


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_release_without_a_stop_writes_nothing(hass: HomeAssistant, unit: Unit) -> None:
    """A release would end away mode."""
    unit.holdings[AWAY_MODE.address - 1] = 1

    await _press(hass, RELEASE)

    unit.api.write_holding_register.assert_not_awaited()


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_release_leaves_the_stop_of_an_alarm_to_the_unit(hass: HomeAssistant, unit: Unit) -> None:
    """The fire risk alarm protects the building."""
    unit.stop(on=True)
    unit.inputs[FIRE_RISK_ALARM.address - 1] = 1

    with pytest.raises(HomeAssistantError) as error:
        await _press(hass, RELEASE)

    assert error.value.translation_key == "emergency_stop_alarm"
    unit.api.write_holding_register.assert_not_awaited()


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
@pytest.mark.parametrize(
    ("alarm", "held"),
    [
        pytest.param(FREEZING_RISK_ALARM, False, id="freeze protection"),
        pytest.param(FIRE_RISK_ALARM, True, id="fire risk alarm"),
    ],
)
async def test_release_fails_when_an_alarm_takes_over(
    hass: HomeAssistant, unit: Unit, alarm: Register[bool], held: bool
) -> None:
    """The freeze protection stops the fans without the emergency stop, so the stop flag alone does not show it."""
    unit.held = held
    unit.stop(on=True)

    async def release_into_an_alarm(address: int, value: int) -> None:
        await unit.write(address, value)
        unit.inputs[alarm.address - 1] = 1

    unit.api.write_holding_register.side_effect = release_into_an_alarm

    with pytest.raises(HomeAssistantError) as error:
        await _press(hass, RELEASE)

    assert error.value.translation_key == "emergency_stop_alarm_after_release"


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_release_fails_while_something_else_holds_the_stop(hass: HomeAssistant, unit: Unit) -> None:
    """The unit accepts the release and turns the stop on again."""
    unit.held = True
    unit.stop(on=True)

    with pytest.raises(HomeAssistantError) as error:
        await _press(hass, RELEASE)

    assert error.value.translation_key == "emergency_stop_held"


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
@pytest.mark.parametrize(
    ("polls", "error_key", "writes"),
    [
        pytest.param(0, "write_failed_unreachable", 0, id="before the release"),
        pytest.param(1, "emergency_stop_unconfirmed", 1, id="after the release"),
    ],
)
async def test_release_fails_without_a_poll_that_shows_it(
    hass: HomeAssistant, unit: Unit, polls: int, error_key: str, writes: int
) -> None:
    """An accepted write alone does not show that the fans run."""
    unit.stop(on=True)
    unit.api.get_data.side_effect = [unit.api.get_data.return_value] * polls + [AirfiApiClientConnectionError("gone")]

    with pytest.raises(HomeAssistantError) as error:
        await _press(hass, RELEASE)

    assert error.value.translation_key == error_key
    assert unit.api.write_holding_register.await_count == writes


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_release_that_cannot_restore_away_mode_shows_that_the_stop_has_ended(
    hass: HomeAssistant, unit: Unit
) -> None:
    """The press fails, and the entities follow the unit at once."""
    unit.holdings[AWAY_MODE.address - 1] = 1
    unit.stop(on=True)

    async def lose_away_mode(address: int, value: int) -> None:
        if address == AWAY_MODE.address:
            raise AirfiApiClientConnectionError("gone")
        await unit.write(address, value)

    unit.api.write_holding_register.side_effect = lose_away_mode

    with pytest.raises(HomeAssistantError) as error:
        await _press(hass, RELEASE)

    assert error.value.translation_key == "write_failed_unreachable"
    state = hass.states.get("binary_sensor.airfi_model_60_l_emergency_stop")
    assert state is not None
    assert state.state == STATE_OFF


@pytest.mark.usefixtures("entity_registry_enabled_by_default", "init_integration")
async def test_release_the_unit_did_not_take_raises_the_error_of_the_write(hass: HomeAssistant, unit: Unit) -> None:
    """The stop is still on, so nothing else is written."""
    unit.stop(on=True)
    unit.api.write_holding_register.side_effect = AirfiApiClientConnectionError("gone")

    with pytest.raises(HomeAssistantError) as error:
        await _press(hass, RELEASE)

    assert error.value.translation_key == "write_failed_unreachable"
    unit.api.write_holding_register.assert_awaited_once_with(FORCED_CONTROL.address, 0)
