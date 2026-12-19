# Using EVNotify in Home Assistant

[Overview](../README.md) · [User guide](usage.md) · [Development](development.md) · [API](api.md) · [Releasing](releasing.md)

## Installation and configuration

1. In Home Assistant 2026.11+, open **Settings → Marketplace** and add
   `https://github.com/EVNotify/home-assistant` as a custom repository, category
   **Integration**.
2. Install **EVNotify**, then add **EVNotify** in **Settings → Devices & services**.
   New Marketplace installations load the config flow immediately. Restart when
   Home Assistant requests it after an update or removal. With legacy HACS/manual
   installation, restart after copying the files.
3. Select **V3 — Current API** or **V2 — Legacy API** for your account, then enter
   the AKey and token from the EVNotify app settings. Leave the optional server
   URL blank for `https://api.evnotify.de` (V3) or `https://app.evnotify.de` (V2).
   Enter a URL only for a local/custom server. The version must match its API;
   the integration does not detect it or fall back between versions.

Manual installation: copy `custom_components/evnotify` to Home Assistant's
`custom_components` directory and restart. Multiple accounts and mixed V2/V3
servers are supported. Each version/server/AKey combination has its own vehicle.
Reauthenticate when a token changes; vehicle and entity IDs remain the same.
To change an account's API version, remove and add the integration again.
Existing installations migrate to V3 automatically without changing entity IDs.

## Vehicle page and features

After setup, **EVNotify appears automatically in Home Assistant's sidebar**.
Open it to see vehicle data. With multiple accounts, use the vehicle selector at
the top of the page. Sensors also work in other dashboards and automations.
The page supports English/German and mobile/light/dark layouts.

| Access | Entities |
| --- | --- |
| V2 | All available SOC, charging, battery health, electrical, energy, temperature and odometer telemetry; cell voltage minimum/maximum/difference and battery fan level; SOC and extended-data update times |
| V3 Free | Battery percentage, last vehicle sample, last server update |
| V3 Premium | Free entities plus display/BMS SOC, battery health, speed, odometer, auxiliary/DC voltage, current, power, energy charged/discharged, battery/outside temperatures, charging status and three charge-port sensors |
| Optional location on V2 | GPS tracker, GPS accuracy and speed; free, off by default |
| Optional location on V3 Premium | GPS tracker, altitude and accuracy; off by default |

V2 has no Premium subscription. Its sidebar shows a voluntary PayPal donation
card to support development and growing recurring server costs. Donations do not
unlock or restrict features. Older V2 servers or vehicles may omit some readings;
those sensors remain unavailable.

V3 Free accounts see a Premium information card. Select **Activate Premium** for
instructions: open **Settings → Subscription** in the EVNotify app with the same
account. There is no separate Home Assistant subscription. Premium entities
appear automatically after an upgrade, within the next polling cycle. After
expiry they become unavailable; free entities continue updating. Entity IDs and
recorded history survive expiry, renewal and Home Assistant restarts.

The main battery sensor prefers display SOC, falling back to BMS SOC when display
SOC is absent. Zero is a valid reading. Missing data stays unavailable, never a
fabricated zero. Accounts can be configured before their first upload.

### Data freshness and units

One shared coordinator refreshes each account every 60 seconds. V3 uses one
request; V2 uses two, plus a third when location tracking is enabled. Requests
have a 10-second timeout. A required request failure makes that refresh unavailable;
the next successful refresh recovers it without combining old and new snapshots.

V3 sample time describes the recorded measurement and server update describes
its upload. V2 exposes **Last SOC update** and **Last extended data update**,
which are separate server receipt times; it has no vehicle sample time for these
streams. Its tracker attributes include `locationTimestamp` (observation time)
and `locationUpdatedAt` (server receipt time). Polling never makes an old reading
fresh, and partial uploads mean a stream update does not guarantee every field
was refreshed. An unset V2 stream timestamp means no uploaded readings, so the
integration hides that stream's database defaults.

Signed battery current/power is preserved. Units are %, km/h, km, V, A, kW, kWh,
°C and meters as appropriate. V2 GPS speed is converted from m/s to km/h and is
available only with location enabled. Battery fan level is a raw number without
an RPM or percentage unit. Cell voltages preserve up to six decimal places.
Cumulative energy and odometer sensors use increasing-total statistics; counter
decreases are treated as resets by Home Assistant.

## Known V3 limitation

The production V3 server currently drops the recorded sample timestamp in its
latest-sync storage. Until [server issue #35](https://github.com/EVNotify/server/issues/35)
is fixed, **Last vehicle sample** is unavailable even when battery data and
**Last server update** are present. Server update time is not a substitute for
measurement time. This does not prevent SOC or Premium telemetry from working.

## Location and credentials

Location tracking is **off by default**. Enable it through the integration's
**Configure** options. Without opt-in, GPS fields are not requested or retained
in the integration's current snapshot. Disabling it reloads the integration and
stops updating location entities. Home Assistant's recorded history remains;
remove it through Home Assistant separately if desired.

Tokens are stored in Home Assistant config entries, not in this repository. Use
HTTPS for cloud services and keep Home Assistant backups private. The EVNotify
token is an account token, not a separately scoped read-only token. V2 requires
credentials in query parameters; the integration omits request URLs from its
error messages. Neither client follows redirects with credentials.
