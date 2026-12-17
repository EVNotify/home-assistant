"""Exercise the HTTP client against a real local aiohttp server."""

import asyncio
from unittest.mock import patch

import aiohttp
import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer

from custom_components.evnotify.api import CannotConnect, EVNotifyClient, InvalidAuth, normalize_url
from custom_components.evnotify.const import DEFAULT_URL


def payload(**kwargs):
    return {"premium": False, "premiumUntil": None, "data": {"soc": 0}, **kwargs}


@pytest.fixture
async def server():
    class FixtureServer:
        status = 200
        data = payload()

        def __init__(self):
            self.requests = []
            self.headers = {}

        async def handler(self, request):
            self.requests.append(request)
            return web.json_response(self.data, status=self.status, headers=self.headers)

    fixture = FixtureServer()
    app = web.Application()
    app.router.add_get("/integrations/homeassistant/123456", fixture.handler)
    async with TestServer(app) as http:
        fixture.url = str(http.make_url("/")).rstrip("/")
        yield fixture


async def fetch(server, *, location=False):
    async with aiohttp.ClientSession() as session:
        return await EVNotifyClient(session, server.url, "123456", "a" * 20).async_snapshot(
            location=location
        )


async def test_request_and_defensive_filtering(server):
    server.data = payload(
        data={
            "soc": 0,
            "socBMS": 50,
            "charging": True,
            "latitude": 52,
            "unknown": "secret",
        }
    )
    snapshot = await fetch(server)
    assert snapshot.data == {"soc": 0}
    request = server.requests[-1]
    assert request.headers["Authorization"] == f"123456 {'a' * 20}"
    assert request.query["includeLocation"] == "false"


async def test_premium_location_signed_values_and_missing_data(server):
    server.data = payload(
        premium=True,
        premiumUntil="2099-01-01T00:00:00Z",
        data={
            "soc": None,
            "dcBatteryPower": -7.2,
            "charging": False,
            "latitude": 0,
            "longitude": 0,
        },
    )
    for location in (False, True):
        snapshot = await fetch(server, location=location)
        assert snapshot.data["soc"] is None
        assert snapshot.data["dcBatteryPower"] == -7.2
        assert snapshot.data["charging"] is False
        assert ("latitude" in snapshot.data) is location


@pytest.mark.parametrize("status", [400, 401, 403])
async def test_invalid_auth(server, status):
    server.status = status
    with pytest.raises(InvalidAuth):
        await fetch(server)


@pytest.mark.parametrize("status", [302, 404, 429, 500, 503])
async def test_transient_and_unsupported_responses(server, status):
    server.status = status
    with pytest.raises(CannotConnect):
        await fetch(server)


@pytest.mark.parametrize(
    "data",
    [
        {},
        [],
        payload(premium="yes"),
        payload(data={}),
        payload(data={"soc": True}),
        payload(data={"soc": float("nan")}),
        payload(data={"soc": 101}),
        payload(data={"soc": 10, "updatedAt": 0}),
        payload(premium=True, data={"soc": 10, "charging": 1}),
    ],
)
async def test_malformed_responses(server, data):
    server.data = data
    with pytest.raises(CannotConnect):
        await fetch(server)


async def test_timeout(server):
    with patch.object(aiohttp.ClientSession, "get", side_effect=asyncio.TimeoutError):
        with pytest.raises(CannotConnect):
            await fetch(server)


@pytest.mark.parametrize(
    "raw,expected",
    [
        (" HTTPS://API.EVNOTIFY.DE:443/ ", DEFAULT_URL),
        ("http://localhost:3000/", "http://localhost:3000"),
        ("http://[::1]:3000/base/", "http://[::1]:3000/base"),
    ],
)
def test_url_normalization(raw, expected):
    assert normalize_url(raw) == expected


@pytest.mark.parametrize(
    "url",
    [
        "ftp://localhost",
        "http://user:token@localhost",
        "http://localhost?token=secret",
        "http://localhost#fragment",
        "http://localhost:999999",
        "not-a-url",
    ],
)
def test_reject_unsafe_urls(url):
    with pytest.raises(ValueError):
        normalize_url(url)


async def test_redirect_is_not_followed(server):
    server.status = 302
    server.headers = {"Location": f"{server.url}/integrations/homeassistant/123456"}
    with pytest.raises(CannotConnect):
        await fetch(server)
    assert len(server.requests) == 1


@pytest.mark.parametrize("value", ["not-a-date", "2026-12-15T12:00:00"])
async def test_timestamp_requires_valid_timezone(server, value):
    server.data = payload(data={"soc": 10, "timestamp": value})
    with pytest.raises(CannotConnect):
        await fetch(server)


async def test_gps_coordinates_validated(server):
    server.data = payload(premium=True, data={"soc": 10, "latitude": 91, "longitude": 0})
    with pytest.raises(CannotConnect):
        await fetch(server, location=True)
