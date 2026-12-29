"""Test that the panel card is served, loaded on every dashboard, and finds its entities."""

import hashlib
import json
from pathlib import Path
import re
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.airfi_home.binary_sensor.alarms import ERROR_CODES
from custom_components.airfi_home.binary_sensor.status import ENTITY_DESCRIPTIONS as STATUS_DESCRIPTIONS
from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.coordinator.ventilation import ALARM_CAUSES, StopCause
from custom_components.airfi_home.utils.frontend import CARD_PATH, CARD_URL
from homeassistant.components.binary_sensor import BinarySensorDeviceClass
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.const import EntityCategory, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

CARD_SOURCES = Path(__file__).parent.parent / "frontend" / "src"
CARD_ROLES = CARD_SOURCES / "roles.json"
CARD_NOTICES = CARD_SOURCES / "notices.json"
CARD_ICONS = CARD_SOURCES / "icons.json"
TRANSLATIONS = Path(__file__).parent.parent / "custom_components" / DOMAIN / "translations"


@pytest.mark.integration
async def test_panel_card_loads_on_every_dashboard(hass: HomeAssistant) -> None:
    """The card's module loads on every dashboard page, its URL carrying the file's hash so a new card reaches browsers."""
    assert await async_setup_component(hass, DOMAIN, {})
    digest = hashlib.sha256(CARD_PATH.read_bytes()).hexdigest()[:12]

    assert f"{CARD_URL}?v={digest}" in hass.data[DATA_EXTRA_MODULE_URL].urls


@pytest.mark.integration
async def test_panel_card_is_served_from_the_integration(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
) -> None:
    """The built card is served from the integration's own folder, and browsers may keep it until it changes."""
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_client()

    response = await client.get(CARD_URL)

    assert response.status == 200
    assert "max-age" in response.headers["Cache-Control"]
    assert "airfi-home-panel-card" in await response.text()


@pytest.mark.integration
async def test_missing_card_leaves_the_integration_loaded(
    hass: HomeAssistant,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A copy of the integration taken from the repository has no built card: it warns, and the rest still loads."""
    with patch("custom_components.airfi_home.utils.frontend.CARD_PATH", tmp_path / "missing.js"):
        assert await async_setup_component(hass, DOMAIN, {})

    assert not any(url.startswith(CARD_URL) for url in hass.data[DATA_EXTRA_MODULE_URL].urls)
    assert "control panel card is missing" in caplog.text


@pytest.mark.integration
async def test_every_entity_the_card_looks_for_exists(
    entity_registry: er.EntityRegistry,
    init_map_2_9_integration: MockConfigEntry,
) -> None:
    """The card finds its entities by translation key, so a renamed key would leave a key on the card dead."""
    wanted = {(platform, key) for platform, key in json.loads(CARD_ROLES.read_text(encoding="utf-8")).values()}
    registered = {
        (entry.domain, entry.translation_key)
        for entry in er.async_entries_for_config_entry(entity_registry, init_map_2_9_integration.entry_id)
    }

    assert wanted
    assert wanted <= registered, wanted - registered


@pytest.mark.integration
async def test_every_sensor_the_card_has_an_icon_for_exists(
    entity_registry: er.EntityRegistry,
    init_map_3_4_integration: MockConfigEntry,
) -> None:
    """The card gives sensors its own icon by translation key, so a renamed key would bring back the integration's."""
    wanted = set(json.loads(CARD_ICONS.read_text(encoding="utf-8")))
    registered = {
        entry.translation_key
        for entry in er.async_entries_for_config_entry(entity_registry, init_map_3_4_integration.entry_id)
        if entry.domain == Platform.SENSOR
    }

    assert wanted
    assert wanted <= registered, wanted - registered


@pytest.mark.integration
@pytest.mark.usefixtures("map_2_9_api")
async def test_every_problem_entity_has_a_notice_on_the_card(
    hass: HomeAssistant,
    entity_registry: er.EntityRegistry,
    config_entry: MockConfigEntry,
) -> None:
    """Each fault, alarm and error sensor, the running sensor and the firmware update has a notice, so none is left off.

    The sensors in `binary_sensor/status.py`, such as defrost, are diagnostic too, but show normal operation, so they
    have none.
    """
    config_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(config_entry.entry_id)
    await hass.async_block_till_done()
    notices = [tuple(notice["entity"]) for notice in json.loads(CARD_NOTICES.read_text(encoding="utf-8"))]
    registered = {
        (entry.domain, entry.translation_key)
        for entry in er.async_entries_for_config_entry(entity_registry, config_entry.entry_id)
        if entry.domain in {Platform.BINARY_SENSOR, Platform.UPDATE}
        and entry.translation_key not in {desc.translation_key for desc in STATUS_DESCRIPTIONS}
        and (
            entry.entity_category is EntityCategory.DIAGNOSTIC
            or entry.original_device_class == BinarySensorDeviceClass.RUNNING
        )
    }

    assert registered
    assert set(notices) == registered
    assert len(notices) == len(set(notices))


def test_a_notice_is_hidden_only_by_one_that_exists() -> None:
    """What a notice names as its cause, an entity or a stop cause, has a notice that the card shows instead."""
    notices = json.loads(CARD_NOTICES.read_text(encoding="utf-8"))
    keys = {notice["entity"][1] for notice in notices}
    keys |= {cause for notice in notices for cause in notice.get("stopCauses", {})}

    causes = {cause for notice in notices for cause in notice.get("causes", [])}

    assert causes
    assert causes <= keys
    assert {notice["level"] for notice in notices} == {"fault", "maintenance", "update"}


def test_the_stop_causes_of_the_notices_are_the_running_sensors() -> None:
    """The card compares them with the sensor's attribute, so a renamed cause would show as another stop."""
    notices = json.loads(CARD_NOTICES.read_text(encoding="utf-8"))
    causes = [cause for notice in notices for cause in notice.get("stopCauses", {})]

    assert ALARM_CAUSES < set(causes) <= set(StopCause)
    assert len(causes) == len(set(causes))


def test_each_error_sensor_notice_carries_its_code() -> None:
    """The status line names a fault by the code of its error sensor, and by no code for the other notices."""
    notices = json.loads(CARD_NOTICES.read_text(encoding="utf-8"))

    codes = {notice["entity"][1]: notice.get("code") for notice in notices}

    assert {key: code for key, code in codes.items() if code} == {f"error_e{n}": f"E{n}" for n in ERROR_CODES}


def test_a_notice_with_its_own_text_has_that_text() -> None:
    """The card's own texts for notices exist, as the card would otherwise show nothing in the row."""
    notices = json.loads(CARD_NOTICES.read_text(encoding="utf-8"))
    texts = {notice["text"] for notice in notices if "text" in notice}
    texts |= {text for notice in notices for text in notice.get("stopCauses", {}).values()}

    assert texts
    source = (CARD_SOURCES / "strings.ts").read_text(encoding="utf-8")
    assert all(f"{text}: string;" in source for text in texts)


def test_the_card_has_the_languages_of_the_integration() -> None:
    """The card has a text block for each language the integration is translated into, and its tests check each one."""
    languages = {path.stem for path in TRANSLATIONS.glob("*.json")}
    source = (CARD_SOURCES / "strings.ts").read_text(encoding="utf-8")
    tests = (CARD_SOURCES.parent / "test" / "strings.test.ts").read_text(encoding="utf-8")

    blocks = re.search(r"const STRINGS: Record<string, Strings> = \{([^}]*)\};", source)
    tested = re.search(r"const LANGUAGES = \[([^\]]*)\];", tests)

    assert languages
    assert blocks is not None
    assert tested is not None
    assert {name.strip() for name in blocks[1].split(",")} == languages
    assert {name.strip().strip('"') for name in tested[1].split(",")} == languages
