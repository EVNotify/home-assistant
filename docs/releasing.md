# Releasing and distribution

[Overview](../README.md) · [User guide](usage.md) · [Development](development.md) · [API](api.md) · [Releasing](releasing.md)

## Release checklist

1. Verify the backend endpoint is deployed and responds correctly for free and
   Premium test accounts. The [server contract](api.md#server-contract) describes
   the required behavior.
2. Push the release candidate to this repository and wait for every validation
   job to pass: frontend tests, minimum/current Home Assistant tests, Hassfest,
   and the HACS validator. Review branding warnings in the validation output.
3. Keep `manifest.json`, `pyproject.toml`, and `package.json` versions aligned.
   Create a matching version tag and GitHub release (current version `0.3.0`).
   Keep `uv.lock` current when changing dependencies.
4. Check the [quick start](../README.md#install) and a fresh installation before
   sharing the release.

## Custom repositories and catalog inclusion

Users can add [EVNotify/home-assistant](https://github.com/EVNotify/home-assistant)
as a Marketplace custom repository. Default-catalog inclusion is a separate
submission through [hacs/default](https://github.com/hacs/default); it is not
required for custom-repository installation.

## Future Home Assistant Core contribution

API client code stays inside the integration for v1. A separate PyPI library
and Home Assistant Core submission are possible later, outside this release.

## Documentation branding

The [README banner](assets/evnotify-home-assistant.svg) embeds the original
EVNotify mark and the [official Home Assistant logo](https://www.home-assistant.io/images/home-assistant-logo.svg).
The marks identify their respective projects; keep the original logo assets
intact when updating the banner.
