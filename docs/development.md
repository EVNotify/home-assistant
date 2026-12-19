# Development and local testing

[Overview](../README.md) · [User guide](usage.md) · [Development](development.md) · [API](api.md) · [Releasing](releasing.md)

Run the commands below from the repository root. The fixture environment uses
fake vehicle data and does not change a real EVNotify account.

## Local test environment

Start Docker Desktop or a Docker Engine daemon, then run:

```bash
docker compose up -d
```

Open `http://localhost:8123`, complete Home Assistant onboarding, and add EVNotify:

- **API version:** `V3` or `V2` (both use the same local fixture)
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

Other scenarios: `empty`, `error`, `unauthorized`, and `malformed`. For V2,
`extended_error` and `location_error` simulate a single endpoint failing.
V2 always exposes all telemetry, regardless of the free/Premium scenario;
its sidebar shows a donation card instead of a Premium upsell. Wait up to one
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
Test a changed token through the reauthentication flow. Add a V2 fixture account
alongside V3 and verify separate entities, stream timestamps, cell voltages, fan
level, GPS opt-in, and recovery after an endpoint failure. Restart to confirm
entity IDs persist. Existing V3 accounts migrate automatically without ID changes. Shut down with
`docker compose down`; local configuration remains available for the next run.

## Development and checks

Use Python **3.14.2+**, [uv](https://docs.astral.sh/uv/), and Node.js **22**
for the frontend tests, matching CI:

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
remote metadata checks. Server endpoint HTTP tests live in [EVNotify/server](https://github.com/EVNotify/server)
and use mocked storage/services rather than MongoDB. Run them from that project
when working on the backend.
