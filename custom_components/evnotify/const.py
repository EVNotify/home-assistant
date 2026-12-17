"""EVNotify integration constants."""

from datetime import timedelta
from hashlib import sha256

DOMAIN = "evnotify"
CONF_AKEY = "akey"
CONF_LOCATION = "location_tracking"
DEFAULT_URL = "https://api.evnotify.de"
UPDATE_INTERVAL = timedelta(seconds=60)
REQUEST_TIMEOUT = 10
PLATFORMS = ["sensor", "binary_sensor", "device_tracker"]


def account_id(url: str, akey: str) -> str:
    """Keep account identities stable without exposing a URL in entity IDs."""
    return f"{sha256(url.encode()).hexdigest()[:12]}_{akey}"
