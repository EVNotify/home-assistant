"""Exercise setup, failures, duplicate detection, options and reauthentication."""

from homeassistant import config_entries
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.data_entry_flow import FlowResultType

from custom_components.evnotify.api import CannotConnect, InvalidAuth
from custom_components.evnotify.const import CONF_AKEY, CONF_LOCATION, DEFAULT_URL, DOMAIN

INPUT = {CONF_AKEY: "123456", CONF_TOKEN: "a" * 20, CONF_URL: DEFAULT_URL}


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
