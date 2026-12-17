"""Fixtures using real Home Assistant config entries and entity platforms."""

from pathlib import Path
from types import MappingProxyType
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant import bootstrap, config_entries, loader
from homeassistant.components import zeroconf
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.evnotify.api import Snapshot
from custom_components.evnotify.const import CONF_AKEY, DEFAULT_URL, DOMAIN, account_id


@pytest.fixture
async def hass(tmp_path):
    """Exercise native HA lifecycle without a version-pinned third-party harness."""
    (tmp_path / "custom_components").symlink_to(
        Path(__file__).parents[1] / "custom_components", target_is_directory=True
    )
    instance = HomeAssistant(str(tmp_path))
    instance.config.time_zone = "UTC"
    loader.async_setup(instance)
    instance.config_entries = config_entries.ConfigEntries(instance, {})
    assert await bootstrap.async_load_base_functionality(instance)
    await async_setup_component(instance, "network", {})
    await zeroconf.async_get_async_instance(instance)
    await async_setup_component(instance, "persistent_notification", {})
    yield instance
    for configured in instance.config_entries.async_entries(DOMAIN):
        await instance.config_entries.async_unload(configured.entry_id)
    await instance.async_stop(force=True)


class TestConfigEntry(config_entries.ConfigEntry):
    """Only the small registration helper needed by these integration tests."""

    __test__ = False

    def add_to_hass(self, hass):
        hass.config_entries._entries[self.entry_id] = self


@pytest.fixture
def entry():
    return TestConfigEntry(
        domain=DOMAIN,
        title="EVNotify 123456",
        unique_id=account_id(DEFAULT_URL, "123456"),
        data={CONF_URL: DEFAULT_URL, CONF_AKEY: "123456", CONF_TOKEN: "a" * 20},
        discovery_keys=MappingProxyType({}),
        minor_version=1,
        options={},
        source="user",
        subentries_data=None,
        version=1,
    )


@pytest.fixture
def snapshot():
    return Snapshot(
        False,
        None,
        {
            "soc": 0,
            "timestamp": "2026-12-15T12:00:00Z",
            "updatedAt": "2026-12-15T12:00:01Z",
        },
    )


@pytest.fixture
def mock_api(snapshot):
    with patch(
        "custom_components.evnotify.api.EVNotifyClient.async_snapshot",
        new_callable=AsyncMock,
        return_value=snapshot,
    ) as mock:
        yield mock
