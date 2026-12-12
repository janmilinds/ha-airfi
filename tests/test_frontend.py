"""Test that the panel card is served, loaded on every dashboard, and finds its entities."""

import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils.frontend import CARD_PATH, CARD_URL
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

CARD_ROLES = Path(__file__).parent.parent / "frontend" / "src" / "roles.json"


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
