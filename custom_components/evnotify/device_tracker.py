"""Optional Premium vehicle GPS tracking."""

from dataclasses import dataclass

from homeassistant.components.device_tracker import SourceType, TrackerEntity

from .entity import EVNotifyEntity, async_discover_entities


@dataclass(frozen=True)
class TrackerDescription:
    key: str = "latitude"
    premium: bool = True
    location: bool = True


async def async_setup_entry(hass, entry, async_add_entities):
    await async_discover_entities(
        hass, entry, async_add_entities, (TrackerDescription(),), EVNotifyTracker
    )


class EVNotifyTracker(EVNotifyEntity, TrackerEntity):
    """Never retain coordinates from a previous entitlement snapshot."""

    _attr_name = "Location"
    _attr_source_type = SourceType.GPS

    def __init__(self, coordinator, entry, description):
        super().__init__(coordinator, entry, description.key, premium=True)

    @property
    def available(self):
        return bool(super().available and self.coordinator.data.data.get("longitude") is not None)

    @property
    def extra_state_attributes(self):
        if not self.available:
            return {}
        return {
            key: self.coordinator.data.data[key]
            for key in ("locationTimestamp", "locationUpdatedAt")
            if self.coordinator.data.data.get(key) is not None
        }

    @property
    def latitude(self):
        return self.coordinator.data.data.get("latitude") if self.available else None

    @property
    def longitude(self):
        return self.coordinator.data.data.get("longitude") if self.available else None

    @property
    def location_accuracy(self):
        if not self.available:
            return 0
        return round(max(0, self.coordinator.data.data.get("accuracy") or 0))
