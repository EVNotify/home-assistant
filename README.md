# EVNotify for Home Assistant

![EVNotify and Home Assistant](docs/assets/evnotify-home-assistant.svg)

**Bring your EVNotify vehicle data into your smart home.**

Watch your battery, build dashboards, and create automations from your vehicle
readings—all from Home Assistant.

- An EVNotify vehicle page, added automatically to your sidebar.
- Support for EVNotify V2 and V3, including custom servers.
- All available telemetry free on V2; battery state of charge free on V3, with
  charging data, temperatures, energy, and more through V3 Premium.
- Optional location tracking, disabled by default; requires Premium on V3.
- Multiple accounts and an English/German interface that works on mobile and in
  dark mode.

On V3, EVNotify Premium also unlocks extra app features and supports ongoing
development. Activate it in the EVNotify app under **Settings → Subscription**.

Requires **Home Assistant 2026.11+** and an **EVNotify account**.

## Support EVNotify

Your donation supports ongoing EVNotify development and helps cover increasing
recurring server costs.

[![Donate via PayPal](https://www.paypalobjects.com/en_US/i/btn/btn_donate_LG.gif)](https://paypal.me/GPlay97)

## Install

1. Open **Settings → Marketplace** in Home Assistant and add
   `https://github.com/EVNotify/home-assistant` as a **custom repository**, with
   category **Integration**.
2. Install **EVNotify**. Restart if Home Assistant requests it.
3. Go to **Settings → Devices & services → Add integration → EVNotify**.

## Quick configuration

1. Select **V3** or **V2** and enter the **AKey** and **token** from your EVNotify
   app settings. Leave the optional server URL blank to use the matching default
   (`https://api.evnotify.de` for V3; `https://app.evnotify.de` for V2).
2. Open **EVNotify** in Home Assistant's sidebar to see your vehicle.
3. To enable optional location tracking, open the integration's **Configure**
   options. Location tracking is free on V2 and requires Premium on V3.

Your sensors can also be added to other dashboards and used in automations.
For manual installation, account management, data availability, and known
limitations, see the [user guide](docs/usage.md).

## Documentation

| Guide | What it covers |
| --- | --- |
| [Using EVNotify](docs/usage.md) | Features, installation options, Premium, privacy, and known limitations |
| [Development and local testing](docs/development.md) | Docker, fixture scenarios, prerequisites, and checks |
| [API reference](docs/api.md) | Server contract, responses, and Home Assistant metadata |
| [Releasing](docs/releasing.md) | Versioning, validation, releases, and catalog inclusion |

Questions or problems? [Open an issue](https://github.com/EVNotify/home-assistant/issues).
