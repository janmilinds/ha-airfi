"""Constants for Airfi."""

from datetime import timedelta
from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

# Integration metadata
DOMAIN = "airfi_home"
ATTRIBUTION = "Data provided by Airfi ventilation unit"

# Configuration keys
CONF_SERIAL_NUMBER = "serial_number"
CONF_MODEL_NAME = "model_name"
CONF_MODBUS_ID = "modbus_id"
CONF_SPEED = "speed"
SECTION_ADVANCED = "advanced"

DEFAULT_MODBUS_PORT = 502
# Zero is the broadcast address, which every unit responds to, so it would accept any unit.
MODBUS_ID_MIN = 1
MODBUS_ID_MAX = 247
UPDATE_INTERVAL = timedelta(seconds=10)
# Must share no factor with UPDATE_INTERVAL: after 5 or an even number of seconds, the polls could stay in step with
# another Modbus client's and collide with them every time. Two in a row would do the same with a client's 3 s interval.
POLL_RETRY_SECONDS = 3

# Firmware check: the only connection to anything but the unit.
FIRMWARE_CHECK_INTERVAL = timedelta(days=1)
FIRMWARE_CHECK_RETRY_SECONDS = 3600

# Discovery configuration
DISCOVERY_OPTION_MANUAL = "manual"
DISCOVERY_OPTION_SCAN_MORE = "scan_more"
DISCOVERY_MULTICAST_GROUP = "239.255.100.200"
DISCOVERY_MULTICAST_PORT = 3000
DISCOVERY_INITIAL_SCAN_TIMEOUT_SECONDS = 5
DISCOVERY_SCAN_TIMEOUT_SECONDS = 10
DISCOVERY_PACKET_TIMEOUT_SECONDS = 2
DISCOVERY_QUIET_PERIOD_SECONDS = 3
DISCOVERY_DEVICE_PORT = 4000
DISCOVERY_LISTENER_RETRY_SECONDS = 60
# The first seven hex digits of the MAC address block registered to Airfi
AIRFI_MAC_PREFIX = "bc97407"

# Recovery configuration
# How long the device must be unreachable before a repairs issue is raised (10 minutes)
RECOVERY_ISSUE_SECONDS = 600

# How long the fans must have been stopped by speed 0 before a repairs issue is raised (30 minutes)
STOPPED_ISSUE_SECONDS = 1800

# How long a fan must have stood with no command stopping it before a repairs issue is raised (10 minutes)
UNEXPLAINED_STOP_ISSUE_SECONDS = 600

# How long the unit's emergency stop must have been on before a repairs issue is raised: two polls, not one odd reading
EMERGENCY_STOP_ISSUE_SECONDS = 5

# Repairs issue identifiers
ISSUE_DEVICE_UNREACHABLE = "device_unreachable"
ISSUE_UNSUPPORTED_FIRMWARE = "unsupported_firmware"
ISSUE_VENTILATION_FAULT = "ventilation_fault"
ISSUE_VENTILATION_STOPPED = "ventilation_stopped"

VENTILATION_FAULT_DOCS_URL = (
    "https://github.com/janmilinds/ha-airfi/blob/main/docs/user/CONFIGURATION.md#ventilation-stopped-unexpectedly"
)

# Device models (byte 11 parsing: index = (model_id - 1) // 2, variant = L if odd else R)
# Variant placeholder {} is replaced with L/R based on model_id parity
AIRFI_MODELS = [
    "60 {}",  # 0x01-0x02 "60L, 60R"
    "100 {}",  # 0x03-0x04 "100L, 100R"
    "150 {}",  # 0x05-0x06 "150L, 150R"
    "130 {}",  # 0x07-0x08 "130L, 130R"
    "250 {} Electric",  # 0x09-0x0A "250L, 250R"
    "250 {} Water",  # 0x0B-0x0C "250L, 250R"
    "350 {} Electric",  # 0x0D-0x0E "350L, 350R"
    "350 {} Water",  # 0x0F-0x10 "350L, 350R"
    "C5 {} Electric",  # 0x11-0x12 "C5LE, C5RE"
    "C5 {} Water",  # 0x13-0x14 "C5LW, C5RW"
    "53 mini {}",  # 0x15-0x16 "53ML, 53MR"
    "53 miniENT {}",  # 0x17-0x18 "53MEL, 53MER"
    "60 ENT {}",  # 0x19-0x1A "60EL, 60ER",
    "130 ENT {}",  # 0x1B-0x1C "130EL, 130ER",
    "150 ENT {}",  # 0x1D-0x1E "150EL, 150ER",
    "250 ENT {} Electric",  # 0x1F-0x20 "250ELE, 250ERE",
    "250 ENT {} Water",  # 0x21-0x22 "250ELW, 250ERW",
    "350 ENT {} Electric",  # 0x23-0x24 "350ELE, 350ERE",
    "350 ENT {} Water",  # 0x25-0x26 "350ELW, 350ERW",
    "ReFit 10 {}",  # 0x27-0x28
    "60 Arctic {}",  # 0x29-0x2A
    "100 Arctic {}",  # 0x2B-0x2C
    "130 Arctic {}",  # 0x2D-0x2E
]
