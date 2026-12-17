"""Coordinate one shared EVNotify request for all entities."""

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import CannotConnect, EVNotifyClient, InvalidAuth, Snapshot
from .const import CONF_LOCATION, DOMAIN, UPDATE_INTERVAL

LOGGER = logging.getLogger(__name__)


class EVNotifyCoordinator(DataUpdateCoordinator[Snapshot]):
    """Replace snapshots atomically, including after a Premium downgrade."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, client: EVNotifyClient) -> None:
        super().__init__(
            hass, LOGGER, config_entry=entry, name=DOMAIN, update_interval=UPDATE_INTERVAL
        )
        self.client = client
        self.location_enabled = entry.options.get(CONF_LOCATION, False)

    async def _async_update_data(self) -> Snapshot:
        try:
            return await self.client.async_snapshot(location=self.location_enabled)
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed("EVNotify credentials are invalid") from err
        except CannotConnect as err:
            raise UpdateFailed("Unable to retrieve EVNotify data") from err
