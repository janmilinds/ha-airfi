"""Test that the panel card is served, loaded on every dashboard, and finds its entities."""

from pathlib import Path
import re

import pytest
from pytest_homeassistant.common import MockConfigEntry
from pytest_homeassistant.typing import ClientSessionGenerator

from custom_components.airfi_home.const import DOMAIN
from custom_components.airfi_home.utils.frontend import CARD_URL
from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_integration
from homeassistant.setup import async_setup_component

CARD_SOURCE = Path(__file__).parent.parent / "frontend" / "src" / "airfi-home-panel-card.ts"


@pytest.mark.integration
async def test_panel_card_loads_on_every_dashboard(hass: HomeAssistant) -> None:
    """The card's module loads on every dashboard page, its URL carrying the version so an update reaches browsers."""
    assert await async_setup_component(hass, DOMAIN, {})
    integration = await async_get_integration(hass, DOMAIN)

    assert f"{CARD_URL}?v={integration.version}" in hass.data[DATA_EXTRA_MODULE_URL].urls


@pytest.mark.integration
async def test_panel_card_is_served_from_the_integration(
    hass: HomeAssistant,
    hass_client: ClientSessionGenerator,
) -> None:
    """The built card is served from the integration's own folder, so users install nothing else."""
    assert await async_setup_component(hass, DOMAIN, {})
    client = await hass_client()

    response = await client.get(CARD_URL)

    assert response.status == 200
    assert "airfi-home-panel-card" in await response.text()


@pytest.mark.integration
async def test_every_entity_the_card_looks_for_exists(
    entity_registry: er.EntityRegistry,
    init_map_2_9_integration: MockConfigEntry,
) -> None:
    """The card finds its entities by translation key, so a renamed key would leave a key on the card dead."""
    roles = re.search(r"const ROLES = \{(.*?)\} as const;", CARD_SOURCE.read_text(encoding="utf-8"), re.DOTALL)
    assert roles is not None
    wanted = set(re.findall(r'\["(\w+)", "(\w+)"\]', roles.group(1)))
    registered = {
        (entry.domain, entry.translation_key)
        for entry in er.async_entries_for_config_entry(entity_registry, init_map_2_9_integration.entry_id)
    }

    assert len(wanted) == 11
    assert wanted <= registered, wanted - registered
