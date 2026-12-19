"""Stable entity identities and entitlement-aware discovery."""

from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import API_V2, CONF_AKEY, DOMAIN
from .coordinator import EVNotifyCoordinator


class EVNotifyEntity(CoordinatorEntity[EVNotifyCoordinator]):
    """An entity backed by a shared snapshot."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, key, *, premium=False) -> None:
        super().__init__(coordinator)
        self.key = key
        self.premium = premium
        self._attr_unique_id = f"{entry.unique_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.unique_id)},
            name=f"EVNotify {entry.data[CONF_AKEY]}"
            + (" (V2)" if coordinator.data.api_version == API_V2 else ""),
            manufacturer="EVNotify",
            model="Vehicle telemetry",
        )

    @property
    def available(self) -> bool:
        return bool(
            super().available
            and self.coordinator.data
            and (not self.premium or self.coordinator.data.full_telemetry)
            and self.coordinator.data.data.get(self.key) is not None
        )


async def async_discover_entities(hass, entry, async_add_entities, specs, factory):
    """Add Premium entities on upgrade and restore known entities on downgrade."""
    coordinator = entry.runtime_data
    registry = er.async_get(hass)
    registered = {
        entity.unique_id for entity in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    added = set()

    @callback
    def discover():
        entities = []
        for spec in specs:
            if not coordinator.data.supports(spec.key):
                continue
            if (
                coordinator.data.api_version == API_V2
                and spec.key == "speed"
                and not coordinator.location_enabled
            ):
                continue
            if spec.key in added:
                continue
            if spec.location and not coordinator.location_enabled:
                continue
            if (
                spec.premium
                and not coordinator.data.full_telemetry
                and f"{entry.unique_id}_{spec.key}" not in registered
            ):
                continue
            added.add(spec.key)
            entities.append(factory(coordinator, entry, spec))
        if entities:
            async_add_entities(entities)

    discover()
    entry.async_on_unload(coordinator.async_add_listener(discover))
