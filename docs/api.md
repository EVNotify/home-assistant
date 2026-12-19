# API reference

[Overview](../README.md) · [User guide](usage.md) · [Development](development.md) · [API](api.md) · [Releasing](releasing.md)

Select the API version explicitly during setup. An omitted URL resolves to
`https://api.evnotify.de` for V3 or `https://app.evnotify.de` for V2. A custom URL
must implement the selected contract; versions are never guessed or retried as
a different API.

## V3 server contract

The dedicated Home Assistant endpoint must be deployed on the selected V3 backend.

```http
GET /integrations/homeassistant/{akey}?includeLocation=false
Authorization: {akey} {token}
```

```json
{
  "premium": false,
  "premiumUntil": null,
  "data": {
    "soc": 72,
    "timestamp": "2026-12-15T12:00:00Z",
    "updatedAt": "2026-12-15T12:00:02Z"
  }
}
```

Free responses whitelist `soc`, `timestamp` and `updatedAt`. Premium responses
add existing telemetry fields. GPS fields require active Premium and
`includeLocation=true`. Empty accounts return `soc: null` with absent timestamps.
Responses use `Cache-Control: no-store`; credentials are never returned.
Premium expiry is a successful free response, not an authentication failure.

The recorded sample timestamp is currently absent in production; see the
[known V3 limitation](usage.md#known-v3-limitation). Do not replace it with an
upload time. Other existing V3 APIs remain unchanged.

## V2 server contract

No dedicated endpoint or backend change is required. Each refresh calls:

```http
GET /soc?akey={akey}&token={token}
GET /extended?akey={akey}&token={token}
```

Location opt-in additionally enables:

```http
GET /location?akey={akey}&token={token}
```

V2 responses are flat objects:

```json
{
  "soc_display": 72,
  "soc_bms": 70,
  "last_soc": 1800000000
}
```

| Endpoint | Legacy fields | Normalized values |
| --- | --- | --- |
| `/soc` | `soc_display`, `soc_bms` | `socDisplay`, `socBMS`; canonical `soc` prefers display, including zero |
| `/soc` | `last_soc` | `lastSocUpdate`, server receipt time in UTC |
| `/extended` | `last_extended` | `lastExtendedUpdate`, server receipt time in UTC |
| `/extended` | `soh`, `charging`, `slow_charge_port`, `normal_charge_port`, `rapid_charge_port` | Battery health and charging booleans |
| `/extended` | `aux_battery_voltage`, `dc_battery_voltage`, `dc_battery_current`, `dc_battery_power` | Voltage (V), signed current (A) and power (kW) |
| `/extended` | `cumulative_energy_charged`, `cumulative_energy_discharged` | `cec`, `ced` in kWh |
| `/extended` | `battery_min_temperature`, `battery_max_temperature`, `battery_inlet_temperature`, `external_temperature` | Battery/outside temperatures in °C |
| `/extended` | `odo`, `battery_cell_voltage_min`, `battery_cell_voltage_max`, `battery_cell_voltage_delta`, `battery_fan_speed` | Odometer in km, cell voltages in V, raw fan level |
| `/location` | `latitude`, `longitude`, `gps_speed`, `accuracy` | GPS coordinates, speed converted from m/s to km/h, accuracy in meters |
| `/location` | `location_timestamp`, `last_location` | Tracker attributes `locationTimestamp` (observation) and `locationUpdatedAt` (receipt) |

Server receipt timestamps are UNIX seconds. Location observation timestamps can
be UNIX seconds or milliseconds. Normalized timestamps are ISO 8601 with UTC
timezone. Numeric strings from SQL decimal columns and boolean `0`/`1` values
are normalized; null/missing readings remain unknown. Unknown fields are ignored.
Unset stream timestamps suppress initial database defaults. V2 has neither a
Premium requirement nor the V3 generic sample/server timestamp sensors.

## Refreshes and account status

One coordinator polls every 60 seconds, with a 10-second timeout per request.
V2 requests run concurrently and form a complete snapshot only when all required
requests succeed. Authentication failures trigger reauthentication; other
failures make entities unavailable until a successful refresh. Redirects are
not followed, and request URLs are omitted from integration errors.

The sidebar uses Home Assistant's connection and entity registry.
`evnotify/subscribe_accounts` supplies read-permission-filtered account status
when unavailable sensors cannot carry attributes. It includes `entry_id`,
`api_version`, `full_telemetry`, `premium`, `premium_until`, `api_available` and
`location_enabled`. V2 has `premium: null`, `premium_until: null` and
`full_telemetry: true`; V3 full telemetry follows its Premium entitlement.
The subscription contains no credentials and makes no vehicle API requests.

When available, the canonical SOC entity exposes `evnotify_api_version`,
`evnotify_full_telemetry`, `evnotify_premium`, `evnotify_premium_until`,
`evnotify_api_available` and `evnotify_location_enabled`. Existing V3 account
identities remain unchanged. V2 identities have a version prefix so both APIs
can coexist, even with the same server URL and AKey.
