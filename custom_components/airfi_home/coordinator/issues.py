"""The repair issues about a unit: raising and resolving them, and which one a stop of the fans gets."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

from custom_components.airfi_home.const import (
    DOMAIN,
    EMERGENCY_STOP_ISSUE_SECONDS,
    ISSUE_VENTILATION_FAULT,
    ISSUE_VENTILATION_STOPPED,
    STOPPED_ISSUE_SECONDS,
    UNEXPLAINED_STOP_ISSUE_SECONDS,
    VENTILATION_FAULT_DOCS_URL,
)
from custom_components.airfi_home.coordinator.ventilation import StopCause
from custom_components.airfi_home.utils import unit_name
from homeassistant.helpers import issue_registry as ir

if TYPE_CHECKING:
    from custom_components.airfi_home.data import AirfiConfigEntry
    from homeassistant.core import HomeAssistant


@dataclass(frozen=True, slots=True)
class StopIssue:
    """How long a stop lasts before its issue, which issue that is, and what it offers."""

    delay: float
    kind: str = ISSUE_VENTILATION_FAULT
    is_fixable: bool = False
    learn_more_url: str | None = VENTILATION_FAULT_DOCS_URL


STOP_ISSUES: dict[StopCause, StopIssue] = {
    StopCause.SPEED_0: StopIssue(
        STOPPED_ISSUE_SECONDS, kind=ISSUE_VENTILATION_STOPPED, is_fixable=True, learn_more_url=None
    ),
    StopCause.FIRE_RISK_ALARM: StopIssue(EMERGENCY_STOP_ISSUE_SECONDS),
    StopCause.FREEZING_RISK: StopIssue(UNEXPLAINED_STOP_ISSUE_SECONDS),
    # As long as one by speed 0: whoever made it knows about it.
    StopCause.OWN_EMERGENCY_STOP: StopIssue(STOPPED_ISSUE_SECONDS, is_fixable=True, learn_more_url=None),
    StopCause.EMERGENCY_STOP: StopIssue(EMERGENCY_STOP_ISSUE_SECONDS, is_fixable=True),
    StopCause.FAN_FAULT: StopIssue(UNEXPLAINED_STOP_ISSUE_SECONDS),
    StopCause.FAN_PROBLEM: StopIssue(UNEXPLAINED_STOP_ISSUE_SECONDS),
}
"""The issue for each cause: soon for a flag that is certain, later for what a passing reading can look like."""


def stop_issue_key(cause: StopCause, *, water_coil: bool) -> str:
    """Return the translation key of the issue that names the cause, with its own text for freezing without a coil."""
    if cause is StopCause.SPEED_0:
        return ISSUE_VENTILATION_STOPPED
    if cause is StopCause.FREEZING_RISK and not water_coil:
        return f"{ISSUE_VENTILATION_FAULT}_{cause}_no_water_coil"
    return f"{ISSUE_VENTILATION_FAULT}_{cause}"


class UnitIssues:
    """The repair issues of one config entry, at most one of each kind, which is an ISSUE_* constant."""

    def __init__(self, hass: HomeAssistant, entry: AirfiConfigEntry) -> None:
        """Initialize for the entry the issues belong to."""
        self._hass = hass
        self._entry = entry

    def _issue_id(self, kind: str) -> str:
        """Return the ID that repairs.py takes the config entry's ID from."""
        return f"{kind}_{self._entry.entry_id}"

    def find(self, kind: str) -> ir.IssueEntry | None:
        """Return the issue, also one Home Assistant kept over a restart that is not raised again yet, or None."""
        return ir.async_get(self._hass).async_get_issue(DOMAIN, self._issue_id(kind))

    def raise_issue(
        self,
        kind: str,
        *,
        is_fixable: bool,
        translation_key: str | None = None,
        severity: ir.IssueSeverity = ir.IssueSeverity.ERROR,
        is_persistent: bool = False,
        learn_more_url: str | None = None,
        data: dict[str, str] | None = None,
        placeholders: dict[str, str] | None = None,
    ) -> None:
        """Raise the issue, or update the open one in place, which keeps that the user has ignored it."""
        ir.async_create_issue(
            self._hass,
            DOMAIN,
            self._issue_id(kind),
            config_entry_id=self._entry.entry_id,
            data={"entry_id": self._entry.entry_id, **(data or {})},
            is_fixable=is_fixable,
            is_persistent=is_persistent,
            learn_more_url=learn_more_url,
            severity=severity,
            translation_key=translation_key or kind,
            translation_placeholders={"name": unit_name(self._hass, self._entry), **(placeholders or {})},
        )

    def resolve(self, kind: str) -> None:
        """Close the issue, if there is one, also one from before a reload."""
        ir.async_delete_issue(self._hass, DOMAIN, self._issue_id(kind))
