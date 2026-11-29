"""The Quality Scale self-assessment is complete and backs the tier the manifest claims, which hassfest checks only for Core."""

import json
from pathlib import Path
from typing import Any

import pytest

from custom_components.airfi_home.const import DOMAIN
from homeassistant.util.yaml import load_yaml_dict

INTEGRATION = Path(__file__).parent.parent / "custom_components" / DOMAIN

TIERS = ("bronze", "silver", "gold", "platinum")
RULES_BY_TIER: dict[str, frozenset[str]] = {
    "bronze": frozenset(
        {
            "action-setup",
            "appropriate-polling",
            "brands",
            "common-modules",
            "config-flow",
            "config-flow-test-coverage",
            "dependency-transparency",
            "docs-actions",
            "docs-conditions",
            "docs-high-level-description",
            "docs-installation-instructions",
            "docs-removal-instructions",
            "docs-triggers",
            "entity-event-setup",
            "entity-unique-id",
            "has-entity-name",
            "runtime-data",
            "test-before-configure",
            "test-before-setup",
            "unique-config-entry",
        }
    ),
    "silver": frozenset(
        {
            "action-exceptions",
            "config-entry-unloading",
            "docs-configuration-parameters",
            "docs-installation-parameters",
            "entity-unavailable",
            "integration-owner",
            "log-when-unavailable",
            "parallel-updates",
            "reauthentication-flow",
            "test-coverage",
        }
    ),
    "gold": frozenset(
        {
            "devices",
            "diagnostics",
            "discovery",
            "discovery-update-info",
            "docs-data-update",
            "docs-examples",
            "docs-known-limitations",
            "docs-supported-devices",
            "docs-supported-functions",
            "docs-troubleshooting",
            "docs-use-cases",
            "dynamic-devices",
            "entity-category",
            "entity-device-class",
            "entity-disabled-by-default",
            "entity-translations",
            "exception-translations",
            "icon-translations",
            "reconfiguration-flow",
            "repair-issues",
            "stale-devices",
        }
    ),
    "platinum": frozenset({"async-dependency", "inject-websession", "strict-typing"}),
}

# Rules only a dependency's maintainers can close; docs/development/QUALITY_SCALE.md names them next to the tier.
EXTERNAL_GAPS = frozenset({"dependency-transparency"})


def _rules() -> dict[str, Any]:
    return load_yaml_dict(str(INTEGRATION / "quality_scale.yaml"))["rules"]


def _status(value: Any) -> str:
    return value["status"] if isinstance(value, dict) else value


@pytest.mark.unit
def test_every_rule_is_assessed_once() -> None:
    """A rule left out reads as nobody having looked at it; an unknown one is a typo."""
    assert set(_rules()) == set().union(*RULES_BY_TIER.values())


@pytest.mark.unit
@pytest.mark.parametrize(("rule", "value"), list(_rules().items()))
def test_rule_status_is_one_core_knows(rule: str, value: Any) -> None:
    """Each rule is done, todo or exempt, as in Home Assistant Core."""
    assert _status(value) in {"done", "todo", "exempt"}, rule


@pytest.mark.unit
@pytest.mark.parametrize(
    ("rule", "value"), [(rule, value) for rule, value in _rules().items() if _status(value) == "exempt"]
)
def test_exempt_rule_says_why(rule: str, value: Any) -> None:
    """An exemption without its reason cannot be checked by the next review."""
    assert isinstance(value, dict), rule
    assert value.get("comment"), f"{rule} is exempt without a reason"


@pytest.mark.unit
def test_manifest_tier_is_backed_by_the_assessment() -> None:
    """Every rule up to the claimed tier is done or exempt, apart from the named dependency gaps."""
    tier = json.loads((INTEGRATION / "manifest.json").read_text(encoding="utf-8"))["quality_scale"]
    assert tier in TIERS
    rules = _rules()
    required = set().union(*(RULES_BY_TIER[name] for name in TIERS[: TIERS.index(tier) + 1]))

    unmet = {rule for rule in required - EXTERNAL_GAPS if _status(rules[rule]) == "todo"}

    assert not unmet, f"manifest claims {tier}, but these rules are todo: {sorted(unmet)}"


@pytest.mark.unit
@pytest.mark.parametrize("rule", sorted(EXTERNAL_GAPS))
def test_external_gap_is_still_open(rule: str) -> None:
    """Once a dependency closes its gap, the rule is marked done and its exception removed here and in the docs."""
    assert _status(_rules()[rule]) == "todo", f"{rule} is met now: remove it from EXTERNAL_GAPS"
