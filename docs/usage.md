# Using EVNotify in Home Assistant

[Overview](../README.md) · [User guide](usage.md) · [Development](development.md) · [API](api.md) · [Releasing](releasing.md)

## Installation and configuration

1. In Home Assistant 2026.11+, open **Settings → Marketplace** and add `https://github.com/EVNotify/home-assistant` as a custom repository, with category **Integration**.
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

## Vehicle page and features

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

### Data freshness and units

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
