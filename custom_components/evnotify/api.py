"""Version-specific EVNotify clients with a shared telemetry model."""

import asyncio
from dataclasses import dataclass
from datetime import UTC, datetime
from math import isfinite
from urllib.parse import urlsplit, urlunsplit

import aiohttp

from .const import API_V2, API_V3, REQUEST_TIMEOUT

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
V2_EXTENDED_FIELDS = {
    "soh": "soh",
    "charging": "charging",
    "slow_charge_port": "slowChargePort",
    "normal_charge_port": "normalChargePort",
    "rapid_charge_port": "rapidChargePort",
    "aux_battery_voltage": "auxBatteryVoltage",
    "dc_battery_voltage": "dcBatteryVoltage",
    "dc_battery_current": "dcBatteryCurrent",
    "dc_battery_power": "dcBatteryPower",
    "cumulative_energy_charged": "cec",
    "cumulative_energy_discharged": "ced",
    "battery_min_temperature": "batteryMinTemperature",
    "battery_max_temperature": "batteryMaxTemperature",
    "battery_inlet_temperature": "batteryInletTemperature",
    "external_temperature": "outsideTemperature",
    "odo": "odo",
    "battery_cell_voltage_min": "batteryCellVoltageMin",
    "battery_cell_voltage_max": "batteryCellVoltageMax",
    "battery_cell_voltage_delta": "batteryCellVoltageDelta",
    "battery_fan_speed": "batteryFanSpeed",
}
V2_LOCATION_FIELDS = {
    "latitude": "latitude",
    "longitude": "longitude",
    "gps_speed": "speed",
    "accuracy": "accuracy",
}
V2_TIMESTAMP_FIELDS = frozenset(
    {"lastSocUpdate", "lastExtendedUpdate", "locationTimestamp", "locationUpdatedAt"}
)
V2_FIELDS = frozenset(
    {"soc", "socDisplay", "socBMS"}
    | set(V2_EXTENDED_FIELDS.values())
    | set(V2_LOCATION_FIELDS.values())
    | V2_TIMESTAMP_FIELDS
)
V3_FIELDS = FREE_FIELDS | NUMERIC_FIELDS | BOOLEAN_FIELDS


class CannotConnect(Exception):
    """Service unavailable or response invalid."""


class InvalidAuth(Exception):
    """Account credentials rejected."""


def normalize_url(value: str) -> str:
    """Allow HTTP(S), without credentials, queries or fragments."""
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
    port = parts.port
    host = parts.hostname.lower()
    if ":" in host:
        host = f"[{host}]"
    if port is not None and (parts.scheme.lower(), port) not in {("http", 80), ("https", 443)}:
        host += f":{port}"
    return urlunsplit((parts.scheme.lower(), host, parts.path.rstrip("/"), "", ""))


@dataclass(frozen=True)
class Snapshot:
    """One complete snapshot. Capabilities are independent of a paid subscription."""

    premium: bool | None
    premium_until: str | None
    data: dict
    api_version: str = API_V3

    @property
    def full_telemetry(self) -> bool:
        return self.api_version == API_V2 or self.premium is True

    def supports(self, key: str) -> bool:
        return key in (V2_FIELDS if self.api_version == API_V2 else V3_FIELDS)


def _validate_ranges(data: dict) -> None:
    for key in ("soc", "socDisplay", "socBMS", "soh"):
        if data.get(key) is not None and not 0 <= data[key] <= 100:
            raise CannotConnect("Invalid battery percentage")
    for key, limit in (("latitude", 90), ("longitude", 180)):
        if data.get(key) is not None and not -limit <= data[key] <= limit:
            raise CannotConnect("Invalid GPS coordinates")


class _HTTPClient:
    def __init__(self, session: aiohttp.ClientSession, url: str, akey: str, token: str) -> None:
        self._session = session
        self._url = url
        self._akey = akey
        self._token = token

    async def _request(self, path: str, *, legacy: bool = False, params=None) -> dict:
        try:
            async with self._session.get(
                f"{self._url}{path}",
                headers={} if legacy else {"Authorization": f"{self._akey} {self._token}"},
                params={"akey": self._akey, "token": self._token} if legacy else params,
                timeout=aiohttp.ClientTimeout(total=REQUEST_TIMEOUT),
                allow_redirects=False,
            ) as response:
                if response.status in ({401, 403} if legacy else {400, 401, 403}):
                    raise InvalidAuth("EVNotify credentials rejected")
                if response.status != 200:
                    raise CannotConnect("EVNotify request failed")
                payload = await response.json()
        except TimeoutError, aiohttp.ClientError, ValueError:
            # In particular, V2 request URLs contain the token. Never expose them.
            raise CannotConnect("Unable to reach EVNotify") from None
        if not isinstance(payload, dict):
            raise CannotConnect("Invalid EVNotify response")
        return payload


class EVNotifyV3Client(_HTTPClient):
    """Dedicated V3 integration endpoint with server-enforced entitlements."""

    async def async_snapshot(self, *, location: bool = False) -> Snapshot:
        payload = await self._request(
            f"/integrations/homeassistant/{self._akey}",
            params={"includeLocation": "true" if location else "false"},
        )
        if (
            type(payload.get("premium")) is not bool
            or not isinstance(payload.get("data"), dict)
            or "soc" not in payload["data"]
            or "premiumUntil" not in payload
            or (
                payload["premiumUntil"] is not None and not isinstance(payload["premiumUntil"], str)
            )
        ):
            raise CannotConnect("Invalid EVNotify response")
        premium = payload["premium"]
        allowed = V3_FIELDS if premium else FREE_FIELDS
        data = {key: value for key, value in payload["data"].items() if key in allowed}
        if not location:
            data = {key: value for key, value in data.items() if key not in LOCATION_FIELDS}
        for key, value in data.items():
            if value is None:
                continue
            if key in NUMERIC_FIELDS and (type(value) not in {float, int} or not isfinite(value)):
                raise CannotConnect("Invalid numeric telemetry")
            if key in BOOLEAN_FIELDS and type(value) is not bool:
                raise CannotConnect("Invalid boolean telemetry")
            if key in {"timestamp", "updatedAt"}:
                if not isinstance(value, str):
                    raise CannotConnect("Invalid timestamp telemetry")
                try:
                    parsed = datetime.fromisoformat(value)
                except ValueError:
                    raise CannotConnect("Invalid timestamp telemetry") from None
                if parsed.tzinfo is None:
                    raise CannotConnect("Timestamp requires timezone")
        _validate_ranges(data)
        return Snapshot(premium, payload["premiumUntil"] if premium else None, data)


def _legacy_number(value):
    """MySQL may serialize decimal columns as strings; never accept booleans as numbers."""
    if value is None:
        return None
    if type(value) not in {int, float, str}:
        raise CannotConnect("Invalid numeric telemetry")
    try:
        number = float(value)
    except ValueError, OverflowError:
        raise CannotConnect("Invalid numeric telemetry") from None
    if not isfinite(number):
        raise CannotConnect("Invalid numeric telemetry")
    return number


def _legacy_timestamp(value, *, milliseconds: bool = False):
    number = _legacy_number(value)
    if number is None or number == 0:
        return None
    if milliseconds and number > 100_000_000_000:
        number /= 1000
    if number < 0:
        raise CannotConnect("Invalid timestamp telemetry")
    try:
        return datetime.fromtimestamp(number, UTC).isoformat()
    except ValueError, OverflowError, OSError:
        raise CannotConnect("Invalid timestamp telemetry") from None


class EVNotifyV2Client(_HTTPClient):
    """Legacy telemetry endpoints; no Premium requirement."""

    async def async_snapshot(self, *, location: bool = False) -> Snapshot:
        paths = ["/soc", "/extended"] + (["/location"] if location else [])
        results = await asyncio.gather(
            *(self._request(path, legacy=True) for path in paths), return_exceptions=True
        )
        # Await every request and prioritize authentication failures over connection errors.
        if any(isinstance(result, InvalidAuth) for result in results):
            raise InvalidAuth("EVNotify credentials rejected") from None
        if any(isinstance(result, Exception) for result in results):
            raise CannotConnect("Unable to retrieve EVNotify telemetry") from None
        soc, extended = results[:2]
        if "last_soc" not in soc or "last_extended" not in extended:
            raise CannotConnect("Invalid EVNotify V2 response")
        data = {"soc": None}
        soc_time = _legacy_timestamp(soc["last_soc"])
        extended_time = _legacy_timestamp(extended["last_extended"])
        if soc_time:
            data.update(
                lastSocUpdate=soc_time,
                socDisplay=_legacy_number(soc.get("soc_display")),
                socBMS=_legacy_number(soc.get("soc_bms")),
            )
            data["soc"] = data["socDisplay"] if data["socDisplay"] is not None else data["socBMS"]
        if extended_time:
            data["lastExtendedUpdate"] = extended_time
            for source, target in V2_EXTENDED_FIELDS.items():
                value = extended.get(source)
                if target in BOOLEAN_FIELDS:
                    if value is not None:
                        if type(value) is bool:
                            data[target] = value
                            continue
                        value = _legacy_number(value)
                        if value not in (0, 1):
                            raise CannotConnect("Invalid boolean telemetry")
                        value = bool(value)
                    data[target] = value
                else:
                    data[target] = _legacy_number(value)
        if location:
            gps = results[2]
            if "last_location" not in gps:
                raise CannotConnect("Invalid EVNotify V2 response")
            location_time = _legacy_timestamp(gps["last_location"])
            if location_time:
                data["locationUpdatedAt"] = location_time
                data["locationTimestamp"] = _legacy_timestamp(
                    gps.get("location_timestamp"), milliseconds=True
                )
                for source, target in V2_LOCATION_FIELDS.items():
                    data[target] = _legacy_number(gps.get(source))
                if data.get("speed") is not None:
                    data["speed"] *= 3.6
                    if not isfinite(data["speed"]):
                        raise CannotConnect("Invalid GPS speed")
        _validate_ranges(data)
        for key in (
            "odo",
            "batteryCellVoltageMin",
            "batteryCellVoltageMax",
            "batteryCellVoltageDelta",
            "batteryFanSpeed",
        ):
            if data.get(key) is not None and data[key] < 0:
                raise CannotConnect("Invalid vehicle telemetry")
        return Snapshot(None, None, data, API_V2)


class EVNotifyClient:
    """Select the explicitly configured API; never guess or fall back between versions."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        url: str,
        akey: str,
        token: str,
        api_version: str = API_V3,
    ) -> None:
        if api_version not in {API_V2, API_V3}:
            raise ValueError("Unsupported EVNotify API version")
        adapter = EVNotifyV2Client if api_version == API_V2 else EVNotifyV3Client
        self._adapter = adapter(session, url, akey, token)

    async def async_snapshot(self, *, location: bool = False) -> Snapshot:
        return await self._adapter.async_snapshot(location=location)
