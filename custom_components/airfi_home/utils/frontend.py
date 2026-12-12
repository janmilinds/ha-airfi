"""Serve the Airfi panel card and load it on every dashboard."""

import hashlib
from pathlib import Path

from custom_components.airfi_home.const import DOMAIN, LOGGER
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

CARD_FILENAME = "airfi-home-panel-card.js"
CARD_URL = f"/{DOMAIN}/{CARD_FILENAME}"
CARD_PATH = Path(__file__).parent.parent / "frontend" / CARD_FILENAME


def _card_digest() -> str:
    """Return a short hash of the built card, which changes whenever the card does."""
    return hashlib.sha256(CARD_PATH.read_bytes()).hexdigest()[:12]


async def async_register_panel_card(hass: HomeAssistant) -> None:
    """Serve the card from the integration's folder and load it on every dashboard page, so users install nothing else.

    Browsers keep the card for a month; the URL carries a hash of the file, so a new card reaches them after a restart.
    The card is built when the release is made, so a copy taken straight from the repository has none: the rest of the
    integration still loads.
    """
    try:
        digest = await hass.async_add_executor_job(_card_digest)
    except FileNotFoundError:
        LOGGER.warning(
            "The control panel card is missing, so dashboards cannot offer it: install the release's ZIP file"
        )
    else:
        await hass.http.async_register_static_paths([StaticPathConfig(CARD_URL, str(CARD_PATH), cache_headers=True)])
        add_extra_js_url(hass, f"{CARD_URL}?v={digest}")
