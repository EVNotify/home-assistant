"""Serve the bundled sidebar without requiring a dashboard resource install."""

import asyncio
from collections.abc import Callable
from pathlib import Path

import voluptuous as vol
from homeassistant import loader
from homeassistant.auth.permissions.const import POLICY_READ
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component, async_when_setup

from .const import API_V3, CONF_API_VERSION, DOMAIN

DATA_PANEL = f"{DOMAIN}_panel"
PANEL_PATH = "evnotify"


class EVNotifyPanel:
    """Share one panel and one static route between all account entries."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.entries: set[str] = set()
        self.registered = False
        self.asset_url: str | None = None
        self._listeners: set[Callable[[], None]] = set()
        self._coordinator_unsubs: dict[str, Callable[[], None]] = {}
        self._websocket_registered = False
        self._lock = asyncio.Lock()
        async_when_setup(hass, "frontend", self._frontend_ready)

    async def _frontend_ready(self, hass: HomeAssistant, domain: str) -> None:
        await self._register()

    async def async_add_entry(self, entry_id: str) -> None:
        self.entries.add(entry_id)
        if entry_id not in self._coordinator_unsubs:
            if entry := self.hass.config_entries.async_get_entry(entry_id):
                self._coordinator_unsubs[entry_id] = entry.runtime_data.async_add_listener(
                    self._notify
                )
        self._notify()
        if "frontend" in self.hass.config.components:
            await self._register()

    async def _register(self) -> None:
        async with self._lock:
            if not self.entries or self.registered:
                return
            if self.asset_url is None:
                integration = await loader.async_get_integration(self.hass, DOMAIN)
                self.asset_url = f"/evnotify-static/{integration.version}/evnotify-panel.js"
                await self.hass.http.async_register_static_paths(
                    [
                        StaticPathConfig(
                            self.asset_url,
                            str(Path(__file__).parent / "frontend" / "evnotify-panel.js"),
                            True,
                        )
                    ]
                )
            await async_setup_component(self.hass, "panel_custom", {})
            if not self._websocket_registered:
                websocket_api.async_register_command(self.hass, websocket_subscribe_accounts)
                self._websocket_registered = True
            await panel_custom.async_register_panel(
                self.hass,
                frontend_url_path=PANEL_PATH,
                webcomponent_name="evnotify-panel",
                sidebar_title="EVNotify",
                sidebar_icon="mdi:car-electric",
                module_url=self.asset_url,
                embed_iframe=False,
                require_admin=False,
            )
            self.registered = True

    async def async_remove_entry(self, entry_id: str) -> None:
        async with self._lock:
            self.entries.discard(entry_id)
            if unsubscribe := self._coordinator_unsubs.pop(entry_id, None):
                unsubscribe()
            self._notify()
            if not self.entries and self.registered:
                frontend.async_remove_panel(self.hass, PANEL_PATH)
                self.registered = False

    @callback
    def _notify(self) -> None:
        for listener in tuple(self._listeners):
            listener()

    @callback
    def async_subscribe(self, listener: Callable[[], None]) -> Callable[[], None]:
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    @callback
    def async_account_status(self, connection: websocket_api.ActiveConnection) -> list[dict]:
        """Publish entitlement, including when HA omits unavailable sensor attributes."""
        registry = er.async_get(self.hass)
        result = []
        for entry_id in sorted(self.entries):
            entry = self.hass.config_entries.async_get_entry(entry_id)
            if entry is None:
                continue
            entities = er.async_entries_for_config_entry(registry, entry_id)
            if not any(
                connection.user.permissions.check_entity(entity.entity_id, POLICY_READ)
                for entity in entities
            ):
                continue
            coordinator = entry.runtime_data
            snapshot = coordinator.data
            result.append(
                {
                    "entry_id": entry_id,
                    "api_version": entry.data.get(CONF_API_VERSION, API_V3),
                    "full_telemetry": snapshot.full_telemetry if snapshot else False,
                    "premium": snapshot.premium if snapshot else None,
                    "premium_until": snapshot.premium_until if snapshot else None,
                    "api_available": coordinator.last_update_success,
                    "location_enabled": coordinator.location_enabled,
                }
            )
        return result


@websocket_api.websocket_command({vol.Required("type"): "evnotify/subscribe_accounts"})
@callback
def websocket_subscribe_accounts(hass, connection, msg) -> None:
    manager = hass.data[DATA_PANEL]

    @callback
    def send_status() -> None:
        connection.send_event(msg["id"], manager.async_account_status(connection))

    connection.subscriptions[msg["id"]] = manager.async_subscribe(send_status)
    connection.send_result(msg["id"])
    send_status()


async def async_add_panel_entry(hass: HomeAssistant, entry_id: str) -> None:
    if DATA_PANEL not in hass.data:
        hass.data[DATA_PANEL] = EVNotifyPanel(hass)
    await hass.data[DATA_PANEL].async_add_entry(entry_id)


async def async_remove_panel_entry(hass: HomeAssistant, entry_id: str) -> None:
    if manager := hass.data.get(DATA_PANEL):
        await manager.async_remove_entry(entry_id)
