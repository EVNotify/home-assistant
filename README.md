# EVNotify for Home Assistant

EVNotify vehicle telemetry for Home Assistant 2026.11 and newer. Battery percentage
and update timestamps are free. EVNotify Premium enables additional telemetry;
purchase or renew Premium through EVNotify's existing subscription flow.

Source and issue tracking: [EVNotify/home-assistant](https://github.com/EVNotify/home-assistant).
The integration can be installed from this repository; it is not yet a
default-catalog listing.

## Install

1. In Home Assistant 2026.11+, open **Settings → Marketplace** and add this public
   GitHub repository as a custom repository, with category **Integration**.
2. Install **EVNotify**, then add **EVNotify** in **Settings → Devices & services**.
   New Marketplace installations with a config flow load immediately. Restart when
   Home Assistant requests it after an update or removal. For legacy HACS/manual
   installation, restart after copying the files.
3. Enter the AKey and token from your EVNotify app settings. Leave the server URL
   at `https://api.evnotify.de` unless you are testing a local/custom server.

Manual installation: copy `custom_components/evnotify` to your Home Assistant
configuration's `custom_components` directory and restart. Multiple accounts are
supported, one vehicle device per server/AKey pair. Reauthenticate when the token
changes; the vehicle and its entity IDs remain the same.

The dedicated server endpoint described below must be deployed before this
integration works. A server without it returns a connection error.

## Available data

After setup, **EVNotify appears automatically in Home Assistant's sidebar**.
Open it to see the battery reading, vehicle sample time, and server update time.
With multiple accounts, use the vehicle selector at the top of the page.

Free accounts see a Premium information card explaining the additional vehicle
data, app features, and support for ongoing development. Select **Activate
Premium** for instructions to open **Settings → Subscription** in the EVNotify
app with the same account. There is no separate Home Assistant subscription.

Premium accounts see grouped vehicle telemetry and their subscription status.
The page updates automatically after upgrades, expiry, or renewal. Location
appears only when enabled in the integration options; it is off by default.
The page supports English/German and mobile/light/dark layouts. Existing sensors
remain available for use in other dashboards and automations.

The sidebar uses Home Assistant's existing connection and entity registry.
`evnotify/subscribe_accounts` supplies read-permission-filtered account status
when unavailable sensors cannot carry attributes. It contains no credentials
and makes no additional vehicle API requests. The canonical SOC entity also
exposes `evnotify_premium`, `evnotify_premium_until`, `evnotify_api_available`, and
`evnotify_location_enabled` metadata when Home Assistant makes its attributes
available.

| Access | Entities |
| --- | --- |
| Free | Battery percentage, last vehicle sample, last server update |
| Premium | Free entities plus display/BMS SOC, battery health, speed, odometer, auxiliary/DC voltage, current, power, energy charged/discharged, battery/outside temperatures, charging status, and three charge-port states |
| Premium + location enabled | GPS tracker, altitude, GPS accuracy |

The free battery sensor uses display SOC, falling back to BMS SOC when display SOC
is absent. Zero percent is a valid reading. Missing data is unavailable, never
fabricated as zero. Newly created accounts can be configured before their first upload.

Premium entities appear automatically after an upgrade, within the next polling
cycle. After expiry they become unavailable; free entities continue updating.
Existing entity IDs are preserved through expiry, renewal, and Home Assistant
restarts. Recorded Home Assistant history is not deleted on expiry.

One shared request runs every 60 seconds with a 10-second timeout. Polling does not
make an old vehicle reading fresh. Sample time describes the latest recorded
sample and server update describes the latest upload. The server merges partial
uploads, so neither timestamp guarantees that every measurement was refreshed.
The integration exposes the server's signed battery current/power unchanged.
Units are %, km/h, km, V, A, kW, kWh, °C, and meters as appropriate. Cumulative
energy and odometer sensors use increasing-total statistics; counter decreases
are treated as resets by Home Assistant.

## Known limitation

The production server currently drops the recorded sample timestamp from
latest-sync storage. Until [server issue #35](https://github.com/EVNotify/server/issues/35)
is fixed, **Last vehicle sample** can be unavailable even when battery data and
**Last server update** are present. Server update time is not a substitute for
the original measurement time. This does not prevent SOC or Premium telemetry
from working.

## Location and credentials

Location tracking is **off by default**. Enable it through the integration's
**Configure** options. Without opt-in, GPS fields are not requested or retained
in the integration's current snapshot. Disabling it reloads the integration and
stops updating location entities. Home Assistant's existing recorded history is
retained; remove that through Home Assistant separately if desired.

Tokens are stored in Home Assistant config entries, not in this repository. Use
HTTPS for the cloud service and keep Home Assistant backups private. The current
EVNotify token is an account token, not a separately scoped read-only token.
The client does not follow redirects with account credentials.

## Local test environment

Start Docker Desktop or a Docker Engine daemon, then run:

```bash
docker compose up -d
```

Open `http://localhost:8123`, complete Home Assistant onboarding, and add EVNotify:

- **AKey:** `123456`
- **Token:** `01234567890123456789`
- **Server URL:** `http://fixture:8080`

Both published ports bind to localhost. Home Assistant configuration and secrets
written into `ha-config/` are excluded from Git, except its seed configuration.

Change fixture scenarios from the host:

```bash
curl -X POST http://localhost:3001/scenario/premium
curl -X POST http://localhost:3001/scenario/expired
curl -X POST http://localhost:3001/scenario/free
```

Other scenarios: `empty`, `error`, `unauthorized`, and `malformed`. Wait up to one
minute for each change. A scenario's telemetry timestamp stays fixed until you
change the scenario again, allowing stale-data behavior to be checked.

To test the real local NestJS server, run it from the sibling `server` project
with its normal MongoDB/environment configuration. Use a disposable account, then
set the integration's server URL to `http://host.docker.internal:3000` (or your
configured port). The server must listen on an address reachable from the Docker
bridge. Never use `localhost` for the host server from inside the container.

Verify free/Premium responses, enable GPS, expire and renew Premium, restart
Home Assistant while expired, and confirm the same entities recover. Create a
simple battery-threshold automation to check that sensor updates trigger actions.
Test a changed token through the reauthentication flow. Shut down with
`docker compose down`; local configuration remains available for the next run.

## Development and checks

Use Python **3.14.2+** and [uv](https://docs.astral.sh/uv/):

```bash
uv sync --group dev --frozen
uv run ruff check .
uv run ruff format --check .
uv run pytest --cov=custom_components.evnotify --cov-report=term-missing
npm test
```

Tests run real Home Assistant config flows, platform setup, entity registration,
and coordinator updates using an isolated configuration directory. HTTP client
tests use a real local aiohttp server. No real account or database is required. The
test fixtures initialize native Home Assistant APIs directly, avoiding a
third-party test harness pinned to an incompatible Home Assistant release.

CI checks the minimum and current-stable Home Assistant versions, Ruff, coverage,
Hassfest, and the HACS validator. A public GitHub repository is needed for the
remote metadata checks. Server endpoint HTTP tests live in the sibling server
project and use mocked storage/services rather than MongoDB.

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

## Release

1. Deploy the dedicated backend endpoint first and verify it against free and
   Premium test accounts.
2. Publish the standalone repository under the URL above. Run all validation
   workflows before releasing.
3. Keep `manifest.json`, `pyproject.toml`, and `package.json` versions aligned; create a matching
   version tag/release (current version `0.2.0`). Keep `uv.lock` current when
   changing dependencies.
4. Users can immediately add the public repository as a Marketplace custom
   repository. Default-catalog inclusion is a separate submission through
   `hacs/default`; it is not required for custom-repository installation.

API client code stays inside the integration for v1. A separate PyPI library
and Home Assistant Core submission are possible later, outside this release.
