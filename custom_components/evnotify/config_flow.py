"""UI setup, reauthentication and privacy options."""

import re

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_TOKEN, CONF_URL
from homeassistant.core import callback
from homeassistant.helpers import selector
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import CannotConnect, EVNotifyClient, InvalidAuth, normalize_url
from .const import (
    API_V2,
    API_V3,
    CONF_AKEY,
    CONF_API_VERSION,
    CONF_LOCATION,
    DEFAULT_URLS,
    DOMAIN,
    account_id,
)

TOKEN_SELECTOR = selector.TextSelector(
    selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
)


def credentials_valid(akey: str, token: str) -> bool:
    """Validate the existing API's AKey and token lengths without assuming hexadecimal."""
    return bool(re.fullmatch(r"[^\s/\\?#]{6}", akey) and re.fullmatch(r"\S{20}", token))


class EVNotifyConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure an EVNotify vehicle account."""

    VERSION = 2

    async def async_step_user(self, user_input=None):
        """Validate account access without requiring Premium or uploaded data."""
        errors = {}
        if user_input is not None:
            akey = user_input[CONF_AKEY].strip()
            token = user_input[CONF_TOKEN].strip()
            try:
                api_version = user_input.get(CONF_API_VERSION, API_V3)
                url = normalize_url(
                    user_input.get(CONF_URL, "").strip() or DEFAULT_URLS[api_version]
                )
                if not credentials_valid(akey, token):
                    raise InvalidAuth
                await self.async_set_unique_id(account_id(url, akey, api_version))
                self._abort_if_unique_id_configured()
                await EVNotifyClient(
                    async_get_clientsession(self.hass), url, akey, token, api_version
                ).async_snapshot()
            except ValueError:
                errors[CONF_URL] = "invalid_url"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=f"EVNotify {akey}" + (" (V2)" if api_version == API_V2 else ""),
                    data={
                        CONF_URL: url,
                        CONF_AKEY: akey,
                        CONF_TOKEN: token,
                        CONF_API_VERSION: api_version,
                    },
                )
        return self.async_show_form(
            step_id="user",
            description_placeholders={
                "v2_url": DEFAULT_URLS[API_V2],
                "v3_url": DEFAULT_URLS[API_V3],
            },
            data_schema=self.add_suggested_values_to_schema(
                vol.Schema(
                    {
                        vol.Required(CONF_API_VERSION, default=API_V3): selector.SelectSelector(
                            selector.SelectSelectorConfig(
                                options=[API_V3, API_V2], translation_key="api_version"
                            )
                        ),
                        vol.Required(CONF_AKEY): str,
                        vol.Required(CONF_TOKEN): TOKEN_SELECTOR,
                        vol.Optional(CONF_URL, default=""): str,
                    }
                ),
                user_input,
            ),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data):
        """Keep the AKey and server fixed while updating the token."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        errors = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            token = user_input[CONF_TOKEN].strip()
            try:
                if not credentials_valid(entry.data[CONF_AKEY], token):
                    raise InvalidAuth
                await EVNotifyClient(
                    async_get_clientsession(self.hass),
                    entry.data[CONF_URL],
                    entry.data[CONF_AKEY],
                    token,
                    entry.data.get(CONF_API_VERSION, API_V3),
                ).async_snapshot()
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(entry, data_updates={CONF_TOKEN: token})
        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_TOKEN): TOKEN_SELECTOR}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return EVNotifyOptionsFlow()


class EVNotifyOptionsFlow(config_entries.OptionsFlow):
    """Opt into location tracking; disabled for new accounts by default."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(
                        CONF_LOCATION, default=self.config_entry.options.get(CONF_LOCATION, False)
                    ): bool
                }
            ),
        )
