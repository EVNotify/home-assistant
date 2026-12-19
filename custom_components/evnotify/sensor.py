"""EVNotify battery and Premium telemetry sensors."""

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfLength,
    UnitOfPower,
    UnitOfSpeed,
    UnitOfTemperature,
)
from homeassistant.util.dt import parse_datetime

from .entity import EVNotifyEntity, async_discover_entities


@dataclass(frozen=True, kw_only=True)
class EVNotifySensorDescription(SensorEntityDescription):
    premium: bool = True
    location: bool = False


def measurement(key, name, device_class, unit, *, total=False, **kwargs):
    return EVNotifySensorDescription(
        key=key,
        name=name,
        device_class=device_class,
        native_unit_of_measurement=unit,
        state_class=SensorStateClass.TOTAL_INCREASING if total else SensorStateClass.MEASUREMENT,
        **kwargs,
    )


SENSORS = (
    EVNotifySensorDescription(
        key="lastSocUpdate",
        name="Last SOC update",
        device_class=SensorDeviceClass.TIMESTAMP,
        premium=False,
    ),
    EVNotifySensorDescription(
        key="lastExtendedUpdate",
        name="Last extended data update",
        device_class=SensorDeviceClass.TIMESTAMP,
        premium=False,
    ),
    measurement(
        "batteryCellVoltageMin",
        "Minimum cell voltage",
        SensorDeviceClass.VOLTAGE,
        UnitOfElectricPotential.VOLT,
        suggested_display_precision=6,
    ),
    measurement(
        "batteryCellVoltageMax",
        "Maximum cell voltage",
        SensorDeviceClass.VOLTAGE,
        UnitOfElectricPotential.VOLT,
        suggested_display_precision=6,
    ),
    measurement(
        "batteryCellVoltageDelta",
        "Cell voltage difference",
        SensorDeviceClass.VOLTAGE,
        UnitOfElectricPotential.VOLT,
        suggested_display_precision=6,
    ),
    measurement("batteryFanSpeed", "Battery fan level", None, None),
    measurement("soc", "Battery", SensorDeviceClass.BATTERY, PERCENTAGE, premium=False),
    EVNotifySensorDescription(
        key="timestamp",
        name="Last vehicle sample",
        device_class=SensorDeviceClass.TIMESTAMP,
        premium=False,
    ),
    EVNotifySensorDescription(
        key="updatedAt",
        name="Last server update",
        device_class=SensorDeviceClass.TIMESTAMP,
        premium=False,
    ),
    measurement("socDisplay", "Display battery", SensorDeviceClass.BATTERY, PERCENTAGE),
    measurement("socBMS", "BMS battery", SensorDeviceClass.BATTERY, PERCENTAGE),
    measurement("soh", "Battery health", None, PERCENTAGE),
    measurement("speed", "Speed", SensorDeviceClass.SPEED, UnitOfSpeed.KILOMETERS_PER_HOUR),
    measurement("odo", "Odometer", SensorDeviceClass.DISTANCE, UnitOfLength.KILOMETERS, total=True),
    measurement(
        "auxBatteryVoltage",
        "Auxiliary battery voltage",
        SensorDeviceClass.VOLTAGE,
        UnitOfElectricPotential.VOLT,
    ),
    measurement(
        "dcBatteryVoltage",
        "Battery voltage",
        SensorDeviceClass.VOLTAGE,
        UnitOfElectricPotential.VOLT,
    ),
    measurement(
        "dcBatteryCurrent",
        "Battery current",
        SensorDeviceClass.CURRENT,
        UnitOfElectricCurrent.AMPERE,
    ),
    measurement("dcBatteryPower", "Battery power", SensorDeviceClass.POWER, UnitOfPower.KILO_WATT),
    measurement(
        "cec", "Energy charged", SensorDeviceClass.ENERGY, UnitOfEnergy.KILO_WATT_HOUR, total=True
    ),
    measurement(
        "ced",
        "Energy discharged",
        SensorDeviceClass.ENERGY,
        UnitOfEnergy.KILO_WATT_HOUR,
        total=True,
    ),
    measurement(
        "batteryMinTemperature",
        "Minimum battery temperature",
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
    ),
    measurement(
        "batteryMaxTemperature",
        "Maximum battery temperature",
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
    ),
    measurement(
        "batteryInletTemperature",
        "Battery inlet temperature",
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
    ),
    measurement(
        "outsideTemperature",
        "Outside temperature",
        SensorDeviceClass.TEMPERATURE,
        UnitOfTemperature.CELSIUS,
    ),
    measurement(
        "altitude", "Altitude", SensorDeviceClass.DISTANCE, UnitOfLength.METERS, location=True
    ),
    measurement(
        "accuracy", "GPS accuracy", SensorDeviceClass.DISTANCE, UnitOfLength.METERS, location=True
    ),
)


async def async_setup_entry(hass, entry, async_add_entities):
    await async_discover_entities(hass, entry, async_add_entities, SENSORS, EVNotifySensor)


class EVNotifySensor(EVNotifyEntity, SensorEntity):
    """One telemetry measurement; no fabricated zeros for absent values."""

    def __init__(self, coordinator, entry, description):
        super().__init__(coordinator, entry, description.key, premium=description.premium)
        self.entity_description = description

    @property
    def extra_state_attributes(self):
        """Expose plan metadata independently of whether a battery reading exists."""
        if self.key != "soc":
            return None
        snapshot = self.coordinator.data
        return {
            "evnotify_api_version": snapshot.api_version if snapshot else None,
            "evnotify_full_telemetry": snapshot.full_telemetry if snapshot else False,
            "evnotify_premium": snapshot.premium if snapshot else None,
            "evnotify_premium_until": snapshot.premium_until if snapshot else None,
            "evnotify_api_available": self.coordinator.last_update_success,
            "evnotify_location_enabled": self.coordinator.location_enabled,
        }

    @property
    def native_value(self):
        if not self.available:
            return None
        value = self.coordinator.data.data.get(self.key)
        if self.entity_description.device_class == SensorDeviceClass.TIMESTAMP:
            parsed = parse_datetime(value)
            return parsed if parsed is not None and parsed.tzinfo is not None else None
        return value
