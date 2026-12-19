"""Legacy wire-format and transport tests against a real HTTP server."""

from unittest.mock import patch

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from custom_components.evnotify.api import CannotConnect, EVNotifyClient, InvalidAuth
from custom_components.evnotify.const import API_V2


@pytest.fixture
async def legacy_server():
    class FixtureServer:
        def __init__(self):
            self.requests = []
            self.statuses = {}
            self.responses = {
                "/soc": {"soc_display": 0, "soc_bms": 70, "last_soc": 1_800_000_000},
                "/extended": {
                    "last_extended": 1_800_000_010,
                    "soh": 98,
                    "charging": 0,
                    "slow_charge_port": "0",
                    "normal_charge_port": 1,
                    "rapid_charge_port": None,
                    "aux_battery_voltage": "12.6",
                    "dc_battery_voltage": 360,
                    "dc_battery_current": -20,
                    "dc_battery_power": -7.2,
                    "cumulative_energy_charged": 2000,
                    "cumulative_energy_discharged": 1800,
                    "battery_min_temperature": -2,
                    "battery_max_temperature": 22,
                    "battery_inlet_temperature": 19,
                    "external_temperature": -5,
                    "odo": 12345,
                    "battery_cell_voltage_min": "3.600000",
                    "battery_cell_voltage_max": "3.620000",
                    "battery_cell_voltage_delta": "0.020000",
                    "battery_fan_speed": 0,
                    "unknown": "discard me",
                },
                "/location": {
                    "latitude": "0.00000000",
                    "longitude": "0.00000000",
                    "gps_speed": 10,
                    "accuracy": 8,
                    "location_timestamp": 1_800_000_005_000,
                    "last_location": 1_800_000_015,
                },
            }

        async def handler(self, request):
            self.requests.append(request)
            if request.query.get("akey") != "123456" or request.query.get("token") != "a" * 20:
                return web.json_response({"error": {"code": 1900}}, status=401)
            return web.json_response(
                self.responses[request.path], status=self.statuses.get(request.path, 200)
            )

    fixture = FixtureServer()
    app = web.Application()
    for path in fixture.responses:
        app.router.add_get(path, fixture.handler)
    async with TestServer(app) as http:
        fixture.url = str(http.make_url("/")).rstrip("/")
        yield fixture


async def fetch(server, *, location=False):
    async with aiohttp.ClientSession() as session:
        return await EVNotifyClient(session, server.url, "123456", "a" * 20, API_V2).async_snapshot(
            location=location
        )


async def test_legacy_auth_mapping_and_free_access(legacy_server):
    snapshot = await fetch(legacy_server)
    assert snapshot.api_version == API_V2
    assert snapshot.premium is None
    assert snapshot.premium_until is None
    assert snapshot.full_telemetry
    assert snapshot.data == {
        "soc": 0,
        "socDisplay": 0,
        "socBMS": 70,
        "lastSocUpdate": "2027-01-15T08:00:00+00:00",
        "lastExtendedUpdate": "2027-01-15T08:00:10+00:00",
        "soh": 98,
        "charging": False,
        "slowChargePort": False,
        "normalChargePort": True,
        "rapidChargePort": None,
        "auxBatteryVoltage": 12.6,
        "dcBatteryVoltage": 360,
        "dcBatteryCurrent": -20,
        "dcBatteryPower": -7.2,
        "cec": 2000,
        "ced": 1800,
        "batteryMinTemperature": -2,
        "batteryMaxTemperature": 22,
        "batteryInletTemperature": 19,
        "outsideTemperature": -5,
        "odo": 12345,
        "batteryCellVoltageMin": 3.6,
        "batteryCellVoltageMax": 3.62,
        "batteryCellVoltageDelta": 0.02,
        "batteryFanSpeed": 0,
    }
    assert {request.path for request in legacy_server.requests} == {"/soc", "/extended"}
    for request in legacy_server.requests:
        assert dict(request.query) == {"akey": "123456", "token": "a" * 20}
        assert "Authorization" not in request.headers
    assert not snapshot.supports("altitude")
    assert not snapshot.supports("timestamp")


async def test_location_opt_in_and_units(legacy_server):
    snapshot = await fetch(legacy_server, location=True)
    assert snapshot.data["latitude"] == snapshot.data["longitude"] == 0
    assert snapshot.data["speed"] == 36
    assert snapshot.data["locationTimestamp"] == "2027-01-15T08:00:05+00:00"
    assert snapshot.data["locationUpdatedAt"] == "2027-01-15T08:00:15+00:00"
    assert len(legacy_server.requests) == 3
    snapshot = await fetch(legacy_server)
    assert "latitude" not in snapshot.data
    assert "speed" not in snapshot.data
    assert "locationTimestamp" not in snapshot.data
    assert [r.path for r in legacy_server.requests].count("/location") == 1


async def test_soc_fallback_and_null_clearing(legacy_server):
    legacy_server.responses["/soc"]["soc_display"] = None
    snapshot = await fetch(legacy_server)
    assert snapshot.data["soc"] == 70
    legacy_server.responses["/soc"]["soc_bms"] = None
    legacy_server.responses["/extended"]["battery_cell_voltage_min"] = None
    snapshot = await fetch(legacy_server)
    assert snapshot.data["soc"] is None
    assert snapshot.data["batteryCellVoltageMin"] is None


async def test_never_uploaded_streams_hide_database_defaults(legacy_server):
    legacy_server.responses["/soc"]["last_soc"] = 0
    legacy_server.responses["/extended"]["last_extended"] = 0
    legacy_server.responses["/location"]["last_location"] = 0
    snapshot = await fetch(legacy_server, location=True)
    assert snapshot.data == {"soc": None}
    assert snapshot.full_telemetry


@pytest.mark.parametrize("status", [400, 401, 403, 404, 422, 429, 500, 503, 302])
async def test_error_statuses(legacy_server, status):
    legacy_server.statuses["/extended"] = status
    error = InvalidAuth if status in {401, 403} else CannotConnect
    with pytest.raises(error) as caught:
        await fetch(legacy_server)
    assert "a" * 20 not in str(caught.value)
    assert legacy_server.url not in str(caught.value)
    assert len(legacy_server.requests) == 2


async def test_partial_failures_do_not_return_a_partial_snapshot(legacy_server):
    assert (await fetch(legacy_server)).data["soc"] == 0
    legacy_server.statuses["/extended"] = 503
    legacy_server.responses["/soc"]["soc_display"] = 80
    with pytest.raises(CannotConnect):
        await fetch(legacy_server)
    legacy_server.statuses["/soc"] = 401
    with pytest.raises(InvalidAuth):
        await fetch(legacy_server)


async def test_location_failure_only_matters_when_enabled(legacy_server):
    legacy_server.statuses["/location"] = 503
    await fetch(legacy_server)
    with pytest.raises(CannotConnect):
        await fetch(legacy_server, location=True)


@pytest.mark.parametrize(
    ("endpoint", "field", "value"),
    [
        ("/soc", "soc_display", 101),
        ("/soc", "soc_display", True),
        ("/soc", "last_soc", "bad"),
        ("/soc", "last_soc", -1),
        ("/soc", "last_soc", 1e100),
        ("/extended", "charging", 2),
        ("/extended", "charging", "false"),
        ("/extended", "dc_battery_current", "NaN"),
        ("/extended", "dc_battery_voltage", "Infinity"),
        ("/extended", "battery_fan_speed", -1),
        ("/extended", "odo", -1),
        ("/extended", "battery_cell_voltage_min", -1),
        ("/location", "latitude", "91"),
        ("/location", "longitude", -181),
        ("/location", "location_timestamp", "bad"),
        ("/location", "gps_speed", 1e308),
    ],
)
async def test_invalid_values_rejected(legacy_server, endpoint, field, value):
    legacy_server.responses[endpoint][field] = value
    with pytest.raises(CannotConnect):
        await fetch(legacy_server, location=True)


@pytest.mark.parametrize("response", [[], None, {"premium": True, "data": {"soc": 12}}])
async def test_wrong_schema_rejected(legacy_server, response):
    legacy_server.responses["/soc"] = response
    with pytest.raises(CannotConnect):
        await fetch(legacy_server)


async def test_transport_errors_do_not_expose_credential_urls(legacy_server):
    with (
        patch.object(aiohttp.ClientSession, "get", side_effect=TimeoutError("?token=secret")),
        pytest.raises(CannotConnect) as caught,
    ):
        await fetch(legacy_server)
    assert "secret" not in str(caught.value)


async def test_real_v2_setup_poll_location_and_recovery(hass, legacy_server):
    """Exercise the whole native config-entry lifecycle with real legacy HTTP responses."""
    from homeassistant.const import CONF_TOKEN, CONF_URL, STATE_UNAVAILABLE
    from homeassistant.data_entry_flow import FlowResultType
    from homeassistant.helpers import entity_registry as er

    from custom_components.evnotify.const import CONF_AKEY, CONF_API_VERSION, CONF_LOCATION, DOMAIN

    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": "user"},
        data={
            CONF_API_VERSION: API_V2,
            CONF_AKEY: "123456",
            CONF_TOKEN: "a" * 20,
            CONF_URL: legacy_server.url,
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    entry = result["result"]
    registry = er.async_get(hass)

    def state(key, platform="sensor"):
        entity_id = registry.async_get_entity_id(platform, DOMAIN, f"{entry.unique_id}_{key}")
        return hass.states.get(entity_id) if entity_id else None

    assert float(state("soc").state) == 0
    assert float(state("socBMS").state) == 70
    assert float(state("batteryCellVoltageDelta").state) == 0.02
    assert state("charging", "binary_sensor").state == "off"
    assert state("timestamp") is None
    assert state("latitude", "device_tracker") is None
    assert {r.path for r in legacy_server.requests} == {"/soc", "/extended"}
    options = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(options["flow_id"], {CONF_LOCATION: True})
    await hass.async_block_till_done()
    assert state("latitude", "device_tracker").attributes["latitude"] == 0
    assert float(state("speed").state) == 36
    legacy_server.statuses["/extended"] = 503
    await entry.runtime_data.async_refresh()
    assert state("soc").state == STATE_UNAVAILABLE
    assert state("latitude", "device_tracker").state == STATE_UNAVAILABLE
    legacy_server.statuses.clear()
    legacy_server.responses["/soc"]["soc_display"] = 82
    await entry.runtime_data.async_refresh()
    assert float(state("soc").state) == 82
