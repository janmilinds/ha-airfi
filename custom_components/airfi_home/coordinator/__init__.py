"""
Data update coordinator package for Airfi.

This package provides the coordinator infrastructure for managing periodic
data updates and distributing them to all entities in the integration.

Package structure:
- base.py: Main coordinator class (AirfiDataUpdateCoordinator)
- data_processing.py: What a poll read from the unit (AirfiDeviceData)
- firmware.py: Daily check of the newest firmware version (AirfiFirmwareCoordinator)
- issues.py: The repair issues about a unit
- ventilation.py: Whether both fans turn, and why and how long they have been stopped

For more information on coordinators:
https://developers.home-assistant.io/docs/integration_fetching_data#coordinated-single-api-poll-for-data-for-all-entities
"""

from .base import AirfiDataUpdateCoordinator
from .data_processing import AirfiDeviceData
from .firmware import AirfiFirmwareCoordinator

__all__ = ["AirfiDataUpdateCoordinator", "AirfiDeviceData", "AirfiFirmwareCoordinator"]
