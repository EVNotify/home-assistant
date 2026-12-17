"""Asynchronous client for the dedicated EVNotify endpoint."""

from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from urllib.parse import urlsplit, urlunsplit

import aiohttp

from .const import REQUEST_TIMEOUT

FREE_FIELDS = frozenset({"soc", "timestamp", "updatedAt"})
NUMERIC_FIELDS = frozenset(
    {
        "soc",
        "socDisplay",
        "socBMS",
        "soh",
        "speed",
        "odo",
        "auxBatteryVoltage",
        "dcBatteryVoltage",
        "dcBatteryCurrent",
        "dcBatteryPower",
        "cec",
        "ced",
        "batteryMinTemperature",
        "batteryMaxTemperature",
        "batteryInletTemperature",
        "outsideTemperature",
        "latitude",
        "longitude",
        "altitude",
        "accuracy",
    }
)
BOOLEAN_FIELDS = frozenset({"charging", "slowChargePort", "normalChargePort", "rapidChargePort"})
LOCATION_FIELDS = frozenset({"latitude", "longitude", "altitude", "accuracy"})


class CannotConnect(Exception):
    """Service unavailable or response invalid."""


class InvalidAuth(Exception):
    """Account credentials rejected."""


def normalize_url(value: str) -> str:
    """Allow HTTPS and local HTTP, without credentials, queries or fragments."""
    parts = urlsplit(value.strip())
    if (
        parts.scheme.lower() not in {"http", "https"}
        or not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
    ):
        raise ValueError("Invalid server URL")
    # Accessing port also validates it, including nonnumeric or out-of-range values.
    port = parts.port
    host = parts.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    if port is not None and (parts.scheme.lower(), port) not in {("http", 80), ("https", 443)}:
        host += f":{port}"
    return urlunsplit((parts.scheme.lower(), host, parts.path.rstrip("/"), "", ""))


@dataclass(frozen=True)
class Snapshot:
    """A complete, entitlement-filtered snapshot. Never merge across requests."""

    premium: bool
    premium_until: str | None
    data: dict


class EVNotifyClient:
    """Use Home Assistant's shared aiohttp session."""

    def __init__(self, session: aiohttp.ClientSession, url: str, akey: str, token: str) -> None:
        self._session = session
        self._url = normalize_url(url)
        self._akey = akey
        self._token = token

    async def async_snapshot(self, *, location: bool = False) -> Snapshot:
        """Fetch telemetry without following redirects carrying credentials."""
        try:
            async with self._session.get(
                f"{self._url}/integrations/homeassistant/{self._akey}",
                headers={"Authorization": f"{self._akey} {self._token}"},
                params={"includeLocation": "true" if location else "false"},
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                allow_redirects=False,
            ) as response:
                if response.status in {400, 401, 403}:
                    raise InvalidAuth
                if response.status != 200:
                    raise CannotConnect("EVNotify request failed")
                payload = await response.json()
        except TimeoutError, aiohttp.ClientError, ValueError:
            # Do not log request exceptions: their URLs can contain the AKey.
            raise CannotConnect("Unable to retrieve EVNotify data") from None
        if (
            not isinstance(payload, dict)
            or type(payload.get("premium")) is not bool
            or not isinstance(payload.get("data"), dict)
            or "soc" not in payload["data"]
            or "premiumUntil" not in payload
            or (
                payload["premiumUntil"] is not None and not isinstance(payload["premiumUntil"], str)
            )
        ):
            raise CannotConnect("Invalid EVNotify response")
        premium = payload["premium"]
        allowed = FREE_FIELDS | NUMERIC_FIELDS | BOOLEAN_FIELDS if premium else FREE_FIELDS
        data = {key: value for key, value in payload["data"].items() if key in allowed}
        if not location:
            data = {key: value for key, value in data.items() if key not in LOCATION_FIELDS}
        for key, value in list(data.items()):
            if value is None:
                continue
            if key in NUMERIC_FIELDS and (type(value) not in {float, int} or not isfinite(value)):
                raise CannotConnect("Invalid numeric telemetry")
            if key in BOOLEAN_FIELDS and type(value) is not bool:
                raise CannotConnect("Invalid boolean telemetry")
            if key in {"timestamp", "updatedAt"} and not isinstance(value, str):
                raise CannotConnect("Invalid timestamp telemetry")
            if key in {"timestamp", "updatedAt"}:
                try:
                    parsed = datetime.fromisoformat(value)
                except ValueError:
                    raise CannotConnect("Invalid timestamp telemetry") from None
                if parsed.tzinfo is None:
                    raise CannotConnect("Timestamp requires a timezone")
        for key in ("soc", "socDisplay", "socBMS", "soh"):
            if data.get(key) is not None and not 0 <= data[key] <= 100:
                raise CannotConnect("Invalid battery percentage")
        for key, limit in (("latitude", 90), ("longitude", 180)):
            if data.get(key) is not None and not -limit <= data[key] <= limit:
                raise CannotConnect("Invalid GPS coordinates")
        return Snapshot(premium, payload["premiumUntil"] if premium else None, data)
