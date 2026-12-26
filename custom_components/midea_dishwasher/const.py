"""Constants for midea_dishwasher."""

from logging import Logger, getLogger

LOGGER: Logger = getLogger(__package__)

DOMAIN = "midea_dishwasher"
ATTRIBUTION = "Data provided by the local Midea LAN V3 protocol"

DEFAULT_PORT = 6444
DEFAULT_SCAN_INTERVAL_SECONDS = 30
MIN_SCAN_INTERVAL_SECONDS = 10

UNREACHABLE_POLLS_BEFORE_ISSUE = 3

# How many handshakes in a row have to fail before the credentials are the suspect.
REFUSED_HANDSHAKES_BEFORE_REAUTH = 3

CONF_KEY = "key"

TOKEN_HEX_LENGTH = 128
KEY_HEX_LENGTH = 64
