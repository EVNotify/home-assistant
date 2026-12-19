"""Exercise setup, failures, duplicate detection, options and reauthentication."""

from homeassistant import config_entries
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.data_entry_flow import FlowResultType

from custom_components.evnotify.api import CannotConnect, InvalidAuth
from custom_components.evnotify.const import (
    API_V3,
    CONF_AKEY,
    CONF_API_VERSION,
    CONF_LOCATION,
    DEFAULT_URL,
    DOMAIN,
)

INPUT = {CONF_API_VERSION: API_V3, CONF_AKEY: "123456", CONF_TOKEN: "a" * 20, CONF_URL: DEFAULT_URL}


async def test_user_setup_free_and_empty_account(hass, mock_api, snapshot):
    mock_api.return_value = type(snapshot)(False, None, {"soc": None})
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == INPUT
    await hass.async_block_till_done()


async def test_duplicate_account_normalizes_url(hass, entry, mock_api):
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data={**INPUT, CONF_URL: f"{DEFAULT_URL.upper()}:443/"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_setup_errors(hass, mock_api):
    for exception, expected in [(InvalidAuth, "invalid_auth"), (CannotConnect, "cannot_connect")]:
        mock_api.side_effect = exception
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": "user"}, data=INPUT
        )
        assert result["errors"] == {"base": expected}
        hass.config_entries.flow.async_abort(result["flow_id"])
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data={**INPUT, CONF_URL: "http://user:secret@localhost"}
    )
    assert result["errors"] == {CONF_URL: "invalid_url"}


async def test_invalid_credential_shape(hass, mock_api):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data={**INPUT, CONF_AKEY: "../bad"}
    )
    assert result["errors"] == {"base": "invalid_auth"}
    mock_api.assert_not_called()


async def test_reauthentication(hass, entry, mock_api):
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_TOKEN: "b" * 20}
    )
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_TOKEN] == "b" * 20
    await hass.async_block_till_done()


async def test_location_options(hass, entry, mock_api):
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_LOCATION: True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options[CONF_LOCATION] is True


async def test_multiple_accounts(hass, entry, mock_api):
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data={**INPUT, CONF_AKEY: "654321"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id != entry.unique_id
    await hass.async_block_till_done()


async def test_reauthentication_errors(hass, entry, mock_api):
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    flow_id = result["flow_id"]
    for token, side_effect, expected in [
        ("short", None, "invalid_auth"),
        ("b" * 20, InvalidAuth, "invalid_auth"),
        ("b" * 20, CannotConnect, "cannot_connect"),
    ]:
        mock_api.side_effect = side_effect
        result = await hass.config_entries.flow.async_configure(flow_id, {CONF_TOKEN: token})
        assert result["errors"] == {"base": expected}
    assert entry.data[CONF_TOKEN] == "a" * 20


async def test_version_defaults_custom_urls_and_adapter_selection(hass, mock_api):
    from unittest.mock import patch

    from custom_components.evnotify.api import EVNotifyClient
    from custom_components.evnotify.const import API_V2, DEFAULT_URLS

    for version, custom_url in [
        (API_V2, ""),
        (API_V3, ""),
        (API_V2, "http://localhost:3001/base/"),
    ]:
        expected_url = custom_url.rstrip("/") or DEFAULT_URLS[version]
        with patch(
            "custom_components.evnotify.config_flow.EVNotifyClient", wraps=EVNotifyClient
        ) as client:
            result = await hass.config_entries.flow.async_init(
                DOMAIN,
                context={"source": "user"},
                data={**INPUT, CONF_API_VERSION: version, CONF_URL: custom_url},
            )
        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == "EVNotify 123456" + (" (V2)" if version == API_V2 else "")
        assert result["data"][CONF_API_VERSION] == version
        assert result["data"][CONF_URL] == expected_url
        assert client.call_args.args[1:] == (expected_url, "123456", "a" * 20, version)
        await hass.async_block_till_done()


async def test_version_is_part_of_new_v2_identity(hass, entry, mock_api):
    from custom_components.evnotify.const import API_V2

    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data={**INPUT, CONF_API_VERSION: API_V2}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["result"].unique_id != entry.unique_id
    assert result["result"].unique_id.startswith("v2_")
    await hass.async_block_till_done()
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data={**INPUT, CONF_API_VERSION: API_V2}
    )
    assert result["reason"] == "already_configured"


async def test_migration_preserves_existing_account_and_entities(hass, entry, mock_api):
    original_id = entry.unique_id
    original_data = dict(entry.data)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.version == 2
    assert entry.unique_id == original_id
    assert entry.data == {**original_data, CONF_API_VERSION: API_V3}
    from homeassistant.helpers import entity_registry as er

    registry = er.async_get(hass)
    assert registry.async_get_entity_id("sensor", DOMAIN, f"{original_id}_soc") is not None


async def test_v2_reauthentication_preserves_version_and_server(hass, entry, mock_api):
    from unittest.mock import patch

    from custom_components.evnotify.api import EVNotifyClient, Snapshot
    from custom_components.evnotify.const import API_V2

    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry, version=2, data={**entry.data, CONF_API_VERSION: API_V2}
    )
    mock_api.return_value = Snapshot(None, None, {"soc": 0}, API_V2)
    assert await hass.config_entries.async_setup(entry.entry_id)
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": config_entries.SOURCE_REAUTH, "entry_id": entry.entry_id},
        data=entry.data,
    )
    with patch(
        "custom_components.evnotify.config_flow.EVNotifyClient", wraps=EVNotifyClient
    ) as client:
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_TOKEN: "b" * 20}
        )
    assert result["reason"] == "reauth_successful"
    assert client.call_args.args[1:] == (DEFAULT_URL, "123456", "b" * 20, API_V2)
    assert entry.data[CONF_API_VERSION] == API_V2
    assert entry.data[CONF_URL] == DEFAULT_URL
    await hass.async_block_till_done()


async def test_setup_error_preserves_version_and_custom_url(hass, mock_api):
    from custom_components.evnotify.const import API_V2

    mock_api.side_effect = CannotConnect
    supplied = {**INPUT, CONF_API_VERSION: API_V2, CONF_URL: "http://localhost:1234"}
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}, data=supplied
    )
    assert result["errors"] == {"base": "cannot_connect"}
    suggestions = {
        key.schema: key.description.get("suggested_value") for key in result["data_schema"].schema
    }
    assert suggestions[CONF_API_VERSION] == API_V2
    assert suggestions[CONF_URL] == supplied[CONF_URL]
    hass.config_entries.flow.async_abort(result["flow_id"])
