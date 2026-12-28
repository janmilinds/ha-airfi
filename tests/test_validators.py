"""Test the connection check of the Airfi config and repair flows."""

from unittest.mock import AsyncMock, patch

import pytest

from custom_components.airfi_home.api import (
    AirfiApiClient,
    AirfiApiClientConnectionError,
    AirfiApiClientModbusError,
    AirfiApiClientNoResponseError,
)
from custom_components.airfi_home.config_flow_handler.validators import connection_error


@pytest.mark.unit
@pytest.mark.parametrize(
    ("lookup", "error"),
    [
        pytest.param([100, 310, 270], None, id="supported"),
        pytest.param([100, 381, 150], "unsupported_device", id="register-map-1.5"),
        pytest.param([100, 320, 300], "unsupported_device", id="blocklisted-firmware"),
        pytest.param([0, 38, 15], "unsupported_device", id="two-digit-map-1.5"),
        pytest.param([0, 0, 0], "cannot_retrieve_data", id="no-version-at-all"),
    ],
)
async def test_unit_is_accepted_by_the_versions_it_reports(lookup: list[int], error: str | None) -> None:
    """A unit that responds is refused when its software is not supported or it reports no versions."""
    with patch.object(AirfiApiClient, "async_get_lookup_registers", AsyncMock(return_value=lookup)):
        assert await connection_error("192.168.1.10", 1) == error


@pytest.mark.unit
@pytest.mark.parametrize(
    ("exception", "error"),
    [
        pytest.param(AirfiApiClientConnectionError("timeout"), "cannot_connect", id="unreachable"),
        pytest.param(AirfiApiClientNoResponseError("silent"), "no_response", id="no-answer"),
        pytest.param(AirfiApiClientModbusError("bad"), "cannot_retrieve_data", id="unreadable"),
    ],
)
async def test_each_failure_has_its_form_error(exception: Exception, error: str) -> None:
    """Each kind of failed check is shown on the form with its own error."""
    with patch.object(AirfiApiClient, "async_get_lookup_registers", AsyncMock(side_effect=exception)):
        assert await connection_error("192.168.1.10", 1) == error


@pytest.mark.unit
async def test_check_is_sent_once_to_the_given_modbus_id() -> None:
    """The check is sent once, to the ID asked for, so a unit that ignores it is reported within one timeout."""
    with patch(
        "custom_components.airfi_home.config_flow_handler.validators.connection.AirfiApiClient"
    ) as mock_client_cls:
        mock_client_cls.return_value.async_get_lookup_registers = AsyncMock(return_value=[100, 310, 270])

        await connection_error("192.168.1.10", 5)

    mock_client_cls.assert_called_once_with(host="192.168.1.10", port=502, unit_id=5, retries=0)
