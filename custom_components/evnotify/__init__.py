"""EVNotify cloud telemetry integration."""

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_TOKEN, CONF_URL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import EVNotifyClient
from .const import API_V3, CONF_AKEY, CONF_API_VERSION, PLATFORMS
from .coordinator import EVNotifyCoordinator
from .panel import async_add_panel_entry, async_remove_panel_entry

type EVNotifyConfigEntry = ConfigEntry[EVNotifyCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: EVNotifyConfigEntry) -> bool:
    """Fetch once before loading all supported entity platforms."""
    client = EVNotifyClient(
        async_get_clientsession(hass),
        entry.data[CONF_URL],
        entry.data[CONF_AKEY],
        entry.data[CONF_TOKEN],
        entry.data.get(CONF_API_VERSION, API_V3),
    )
    coordinator = EVNotifyCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, [Platform(p) for p in PLATFORMS])
    await async_add_panel_entry(hass, entry.entry_id)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: EVNotifyConfigEntry) -> bool:
    """Unload platforms and their discovery listeners."""
    unloaded = await hass.config_entries.async_unload_platforms(
        entry, [Platform(p) for p in PLATFORMS]
    )
    if unloaded:
        await async_remove_panel_entry(hass, entry.entry_id)
    return unloaded


async def async_reload_entry(hass: HomeAssistant, entry: EVNotifyConfigEntry) -> None:
    """Apply location and reauthentication changes."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_migrate_entry(hass: HomeAssistant, entry: EVNotifyConfigEntry) -> bool:
    """Existing accounts use V3. Preserve their identity, server and entity registrations."""
    if entry.version > 2:
        return False
    if entry.version == 1:
        hass.config_entries.async_update_entry(
            entry, data={**entry.data, CONF_API_VERSION: API_V3}, version=2
        )
    return True
