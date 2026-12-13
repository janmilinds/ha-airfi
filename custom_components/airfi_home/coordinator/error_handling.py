"""
Error handling utilities for the Airfi coordinator.

This module centralises error classification and logging decisions so that
coordinator/base.py stays focused on data fetching and the outage repair issue.

It logs connection and Modbus failures at the appropriate severity.
"""

from custom_components.airfi_home.const import LOGGER


def log_modbus_failure(exception: Exception, context: str) -> None:
    """Log a Modbus communication failure with context.

    Uses debug level — Home Assistant already surfaces coordinator update
    failures to the user via UpdateFailed, so additional warning/error
    logging here would be duplicative and noisy.

    Args:
        exception: The exception that caused the failure.
        context: Short description of what was being attempted, e.g.
                 "initial fetch" or "data fetch".

    Example:
        >>> log_modbus_failure(exception, "initial fetch")
    """
    LOGGER.debug("Modbus failure during %s: %s", context, exception)


def log_connection_failure(exception: Exception, context: str) -> None:
    """Log a TCP connection failure with context.

    Uses debug level for the same reason as log_modbus_failure: coordinator
    update failures are surfaced via UpdateFailed, so warning/error logging
    here would be noisy.

    Args:
        exception: The exception that caused the failure.
        context: Short description of what was being attempted.
    """
    LOGGER.debug("Connection failure during %s: %s", context, exception)
