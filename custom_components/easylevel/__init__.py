# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Tilt sensor EasyLevel by CaraTech."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant

from .coordinator import EasyLevelConfigEntry, EasyLevelCoordinator

PLATFORMS = [Platform.BUTTON, Platform.SENSOR, Platform.SWITCH]


async def async_setup_entry(hass: HomeAssistant, entry: EasyLevelConfigEntry) -> bool:
    """Set up the sensor."""
    coordinator = EasyLevelCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(entry.add_update_listener(_entry_changed))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _entry_changed(hass: HomeAssistant, entry: EasyLevelConfigEntry) -> None:
    entry.runtime_data.async_update_listeners()


async def async_unload_entry(hass: HomeAssistant, entry: EasyLevelConfigEntry) -> bool:
    """Remove the sensor."""
    await entry.runtime_data.stop_live()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
