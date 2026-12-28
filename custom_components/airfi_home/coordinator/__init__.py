"""
Data update coordinator package for Airfi.

This package provides the coordinator infrastructure for managing periodic
data updates and distributing them to all entities in the integration.

Package structure:
- base.py: Main coordinator class (AirfiDataUpdateCoordinator)
- data_processing.py: Data validation, transformation, and caching utilities
- error_handling.py: Logging of connection and Modbus failures
- firmware.py: Daily check of the newest firmware version (AirfiFirmwareCoordinator)
- ventilation.py: Whether both fans turn, and why and how long they have been stopped

For more information on coordinators:
https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
"""

from .base import AirfiDataUpdateCoordinator
from .data_processing import AirfiDeviceData
from .firmware import AirfiFirmwareCoordinator

__all__ = ["AirfiDataUpdateCoordinator", "AirfiDeviceData", "AirfiFirmwareCoordinator"]
