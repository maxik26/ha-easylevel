# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Setup through the user interface."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.device_registry import format_mac
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig

from .const import CONF_ROTATION, DOMAIN, NAME_PREFIX, ROTATIONS

TITLE = "EasyLevel"


class EasyLevelConfigFlow(ConfigFlow, domain=DOMAIN):
    """Add the sensor."""

    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return EasyLevelOptionsFlow()

    async def _use(self, address: str, name: str | None) -> None:
        self._data = {CONF_ADDRESS: address.upper(), CONF_NAME: name}
        await self.async_set_unique_id(format_mac(address))
        self._abort_if_unique_id_configured()
        self._async_abort_entries_match({CONF_ADDRESS: address.upper()})

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        """A box was discovered."""
        await self._use(discovery_info.address, discovery_info.name)
        # Some boxes change their address. Then this is the one that is set up already.
        self._async_abort_entries_match({CONF_NAME: discovery_info.name})
        return await self.async_step_confirm()

    async def async_step_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask before adding it."""
        if user_input is not None:
            return self._create()
        self._set_confirm_only()
        return self.async_show_form(step_id="confirm")

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """The user adds the integration by hand."""
        found = {
            info.address: info.name
            for info in async_discovered_service_info(self.hass, connectable=True)
            if (info.name or "").startswith(NAME_PREFIX)
        }
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self._use(address, found.get(address))
            return self._create()
        if not found:
            return self.async_abort(reason="no_devices_found")
        choices = {address: f"{name} ({address})" for address, name in found.items()}
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Required(CONF_ADDRESS): vol.In(choices)})
        )

    def _create(self) -> ConfigFlowResult:
        return self.async_create_entry(title=TITLE, data=self._data)


class EasyLevelOptionsFlow(OptionsFlow):
    """Change how the box is mounted."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        options = self.config_entry.options
        if user_input is not None:
            return self.async_create_entry(data={**options, **user_input})
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_ROTATION, default=options.get(CONF_ROTATION, "0")
                    ): SelectSelector(
                        SelectSelectorConfig(options=ROTATIONS, translation_key=CONF_ROTATION)
                    )
                }
            ),
        )
