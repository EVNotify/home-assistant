"""Verify real entity lifecycle, shared polling, expiry and restart behavior."""

from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

from custom_components.evnotify.api import CannotConnect, InvalidAuth, Snapshot
from custom_components.evnotify.const import CONF_LOCATION, DOMAIN

PREMIUM_DATA = {
    "soc": 72,
    "socDisplay": 72,
    "socBMS": 70,
    "dcBatteryPower": -7.2,
    "charging": False,
    "latitude": 0,
    "longitude": 0,
    "altitude": 50,
    "accuracy": 8,
}


def state(hass, entry, key, platform="sensor"):
    registry = er.async_get(hass)
    entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{entry.unique_id}_{key}")
    return hass.states.get(entity_id) if entity_id else None


async def setup(hass, entry):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry.runtime_data


async def test_free_only_shared_polling_and_zero(hass, entry, mock_api):
    coordinator = await setup(hass, entry)
    assert state(hass, entry, "soc").state == "0"
    assert state(hass, entry, "soc").attributes["evnotify_premium"] is False
    assert state(hass, entry, "soc").attributes["evnotify_api_available"] is True
    assert state(hass, entry, "soc").attributes["evnotify_location_enabled"] is False
    assert state(hass, entry, "socBMS") is None
    assert state(hass, entry, "latitude", "device_tracker") is None
    assert len(hass.states.async_entity_ids("sensor")) == 3
    assert mock_api.call_count == 1
    mock_api.assert_called_once_with(location=False)
    # Reading entity state never initiates a request.
    for _ in range(10):
        assert state(hass, entry, "soc").state == "0"
    assert mock_api.call_count == 1
    assert coordinator.update_interval.total_seconds() == 60
    await coordinator.async_refresh()
    assert mock_api.call_count == 2
    assert coordinator.data.data["soc"] == 0


async def test_upgrade_expiry_restart_and_renewal(hass, entry, mock_api, snapshot):
    coordinator = await setup(hass, entry)
    mock_api.return_value = Snapshot(True, "2099-01-01T00:00:00Z", PREMIUM_DATA)
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    battery_id = state(hass, entry, "socBMS").entity_id
    assert state(hass, entry, "socBMS").state == "70"
    assert state(hass, entry, "soc").attributes["evnotify_premium"] is True
    assert state(hass, entry, "dcBatteryPower").state == "-7.2"
    assert state(hass, entry, "charging", "binary_sensor").state == "off"
    assert state(hass, entry, "outsideTemperature").state == STATE_UNAVAILABLE
    assert state(hass, entry, "latitude", "device_tracker") is None
    mock_api.return_value = snapshot
    await coordinator.async_refresh()
    assert state(hass, entry, "socBMS").state == STATE_UNAVAILABLE
    assert state(hass, entry, "soc").attributes["evnotify_premium"] is False
    assert state(hass, entry, "soc").state == "0"
    assert "dcBatteryPower" not in coordinator.data.data
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, entry, "socBMS").entity_id == battery_id
    assert state(hass, entry, "socBMS").state == STATE_UNAVAILABLE
    mock_api.return_value = Snapshot(True, "2099-01-01T00:00:00Z", PREMIUM_DATA)
    await entry.runtime_data.async_refresh()
    assert state(hass, entry, "socBMS").state == "70"
    assert state(hass, entry, "socBMS").entity_id == battery_id


async def test_optional_location_cleared_on_expiry(hass, entry, mock_api, snapshot):
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={CONF_LOCATION: True})
    mock_api.return_value = Snapshot(True, "2099-01-01T00:00:00Z", PREMIUM_DATA)
    coordinator = await setup(hass, entry)
    mock_api.assert_called_once_with(location=True)
    tracker = state(hass, entry, "latitude", "device_tracker")
    assert tracker.attributes["latitude"] == 0
    assert tracker.attributes["longitude"] == 0
    assert state(hass, entry, "altitude").state == "50"
    mock_api.return_value = snapshot
    await coordinator.async_refresh()
    tracker = state(hass, entry, "latitude", "device_tracker")
    assert tracker.state == STATE_UNAVAILABLE
    assert tracker.attributes.get("latitude") is None
    assert state(hass, entry, "altitude").state == STATE_UNAVAILABLE


async def test_empty_vehicle_data(hass, entry, mock_api):
    mock_api.return_value = Snapshot(False, None, {"soc": None})
    await setup(hass, entry)
    assert state(hass, entry, "soc").state == STATE_UNAVAILABLE
    assert state(hass, entry, "timestamp").state == STATE_UNAVAILABLE


async def test_update_failure_and_recovery(hass, entry, mock_api, snapshot):
    coordinator = await setup(hass, entry)
    mock_api.side_effect = CannotConnect
    await coordinator.async_refresh()
    assert state(hass, entry, "soc").state == STATE_UNAVAILABLE
    mock_api.side_effect = None
    await coordinator.async_refresh()
    assert state(hass, entry, "soc").state == "0"


async def test_startup_connectivity_failure_retries(hass, entry, mock_api):
    mock_api.side_effect = CannotConnect
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_auth_failure_triggers_reauth(hass, entry, mock_api):
    coordinator = await setup(hass, entry)
    mock_api.side_effect = InvalidAuth
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, entry, "soc").state == STATE_UNAVAILABLE
    flows = hass.config_entries.flow.async_progress()
    assert any(flow["context"]["source"] == "reauth" for flow in flows)


async def test_battery_threshold_automation(hass, entry, mock_api):
    coordinator = await setup(hass, entry)
    events = []
    hass.bus.async_listen("evnotify_battery_threshold", events.append)
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": [
                {
                    "alias": "EVNotify battery threshold test",
                    "triggers": [
                        {
                            "trigger": "numeric_state",
                            "entity_id": state(hass, entry, "soc").entity_id,
                            "above": 50,
                        }
                    ],
                    "actions": [{"event": "evnotify_battery_threshold"}],
                }
            ],
        },
    )
    await hass.async_start()
    await hass.async_block_till_done()
    mock_api.return_value = Snapshot(False, None, {"soc": 72})
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert len(events) == 1
