"""Charging and charging-port telemetry."""

from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)

from .entity import EVNotifyEntity, async_discover_entities


@dataclass(frozen=True, kw_only=True)
class EVNotifyBinaryDescription(BinarySensorEntityDescription):
    premium: bool = True
    location: bool = False


SENSORS = (
    EVNotifyBinaryDescription(
        key="charging", name="Charging", device_class=BinarySensorDeviceClass.BATTERY_CHARGING
    ),
    EVNotifyBinaryDescription(
        key="slowChargePort", name="Slow charge port", device_class=BinarySensorDeviceClass.PLUG
    ),
    EVNotifyBinaryDescription(
        key="normalChargePort", name="Normal charge port", device_class=BinarySensorDeviceClass.PLUG
    ),
    EVNotifyBinaryDescription(
        key="rapidChargePort", name="Rapid charge port", device_class=BinarySensorDeviceClass.PLUG
    ),
)


async def async_setup_entry(hass, entry, async_add_entities):
    await async_discover_entities(hass, entry, async_add_entities, SENSORS, EVNotifyBinarySensor)


class EVNotifyBinarySensor(EVNotifyEntity, BinarySensorEntity):
    def __init__(self, coordinator, entry, description):
        super().__init__(coordinator, entry, description.key, premium=True)
        self.entity_description = description

    @property
    def is_on(self):
        return self.coordinator.data.data.get(self.key) if self.available else None
