# API reference

[Overview](../README.md) · [User guide](usage.md) · [Development](development.md) · [API](api.md) · [Releasing](releasing.md)

## Backend requirement

The dedicated Home Assistant endpoint must be deployed on the selected backend
before the integration can connect. A server without it returns a connection
error. Custom servers must implement the contract below.

## Server contract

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

Free responses strictly whitelist `soc`, `timestamp`, and `updatedAt`.
Premium responses additionally include existing telemetry fields. GPS fields
require both active Premium and `includeLocation=true`. Empty accounts return
`soc: null` with absent timestamps. Credentials and account identifiers are not
part of the returned telemetry. Responses use `Cache-Control: no-store`.

Authentication failures trigger reauthentication; transient failures make
entities unavailable and are retried. Premium expiry is a successful free-tier
response, not an authentication error. The endpoint enforces service access;
other existing EVNotify APIs remain unchanged and could be used independently.

The recorded sample timestamp can currently be absent from real production
responses; see the [known limitation](usage.md#known-limitation). Do not use
server update time as a replacement for recorded measurement time.

## Home Assistant WebSocket and entity metadata

The sidebar uses Home Assistant's existing connection and entity registry.
`evnotify/subscribe_accounts` supplies read-permission-filtered account status
when unavailable sensors cannot carry attributes. It contains no credentials
and makes no additional vehicle API requests. The canonical SOC entity also
exposes `evnotify_premium`, `evnotify_premium_until`, `evnotify_api_available`, and
`evnotify_location_enabled` metadata when Home Assistant makes its attributes
available.
