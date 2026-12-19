"""One shared sidebar, lazy frontend loading, and stable sensor metadata."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch

from homeassistant.const import EVENT_COMPONENT_LOADED

from custom_components.evnotify.panel import (
    DATA_PANEL,
    async_add_panel_entry,
    async_remove_panel_entry,
    websocket_subscribe_accounts,
)


async def test_shared_panel_lifecycle_and_static_asset_reuse(hass):
    http = SimpleNamespace(async_register_static_paths=AsyncMock())
    with (
        patch.object(hass, "http", http, create=True),
        patch("custom_components.evnotify.panel.async_setup_component", return_value=True),
        patch("custom_components.evnotify.panel.panel_custom.async_register_panel") as register,
        patch("custom_components.evnotify.panel.websocket_api.async_register_command"),
        patch("custom_components.evnotify.panel.frontend.async_remove_panel") as remove,
    ):
        await async_add_panel_entry(hass, "first")
        register.assert_not_called()
        hass.config.components.add("frontend")
        hass.bus.async_fire(EVENT_COMPONENT_LOADED, {"component": "frontend"})
        await hass.async_block_till_done()
        assert register.call_count == 1
        assert register.call_args.kwargs["frontend_url_path"] == "evnotify"
        assert register.call_args.kwargs["sidebar_title"] == "EVNotify"
        assert register.call_args.kwargs["require_admin"] is False
        assert "/0.3.0/" in register.call_args.kwargs["module_url"]
        assert http.async_register_static_paths.call_count == 1

        await async_add_panel_entry(hass, "second")
        assert register.call_count == 1
        await async_remove_panel_entry(hass, "first")
        remove.assert_not_called()
        await async_remove_panel_entry(hass, "second")
        remove.assert_called_once_with(hass, "evnotify")

        await async_add_panel_entry(hass, "first")
        assert register.call_count == 2
        assert http.async_register_static_paths.call_count == 1


async def test_unloaded_entry_does_not_create_late_sidebar(hass):
    with patch("custom_components.evnotify.panel.panel_custom.async_register_panel") as register:
        await async_add_panel_entry(hass, "first")
        await async_remove_panel_entry(hass, "first")
        hass.config.components.add("frontend")
        hass.bus.async_fire(EVENT_COMPONENT_LOADED, {"component": "frontend"})
        await hass.async_block_till_done()
        register.assert_not_called()
        assert not hass.data[DATA_PANEL].registered


async def test_status_subscription_survives_missing_data_and_outages(hass, entry, mock_api):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    connection = SimpleNamespace(
        user=SimpleNamespace(permissions=SimpleNamespace(check_entity=Mock(return_value=True))),
        subscriptions={},
        send_result=Mock(),
        send_event=Mock(),
    )
    websocket_subscribe_accounts(hass, connection, {"id": 7})
    assert mock_api.call_count == 1  # Opening the page never polls the vehicle API.
    status = connection.send_event.call_args.args[1][0]
    assert status == {
        "entry_id": entry.entry_id,
        "api_version": "v3",
        "full_telemetry": False,
        "premium": False,
        "premium_until": None,
        "api_available": True,
        "location_enabled": False,
    }

    from custom_components.evnotify.api import CannotConnect, Snapshot

    mock_api.side_effect = CannotConnect
    await entry.runtime_data.async_refresh()
    status = connection.send_event.call_args.args[1][0]
    assert status["api_available"] is False
    assert status["premium"] is False
    mock_api.side_effect = None
    mock_api.return_value = Snapshot(True, "2099-01-01T00:00:00Z", {"soc": None})
    await entry.runtime_data.async_refresh()
    status = connection.send_event.call_args.args[1][0]
    assert status["api_available"] is True
    assert status["premium"] is True

    connection.user.permissions.check_entity.return_value = False
    assert hass.data[DATA_PANEL].async_account_status(connection) == []
    connection.subscriptions[7]()
    connection.send_event.reset_mock()
    await entry.runtime_data.async_refresh()
    connection.send_event.assert_not_called()
