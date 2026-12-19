"""EVNotify integration constants."""

from datetime import timedelta
from hashlib import sha256

DOMAIN = "evnotify"
CONF_AKEY = "akey"
CONF_LOCATION = "location_tracking"
CONF_API_VERSION = "api_version"
API_V2 = "v2"
API_V3 = "v3"
DEFAULT_URL = "https://api.evnotify.de"
DEFAULT_URLS = {API_V2: "https://app.evnotify.de", API_V3: DEFAULT_URL}
UPDATE_INTERVAL = timedelta(seconds=60)
REQUEST_TIMEOUT = 10
PLATFORMS = ["sensor", "binary_sensor", "device_tracker"]


def account_id(url: str, akey: str, api_version: str = API_V3) -> str:
    """Keep account identities stable without exposing a URL in entity IDs."""
    identity = f"{sha256(url.encode()).hexdigest()[:12]}_{akey}"
    return f"v2_{identity}" if api_version == API_V2 else identity
