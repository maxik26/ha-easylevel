# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Switch for the live measurement."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import EasyLevelConfigEntry, EasyLevelCoordinator
from .entity import EasyLevelEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EasyLevelConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the switch."""
    async_add_entities([EasyLevelLiveSwitch(entry.runtime_data)])


class EasyLevelLiveSwitch(EasyLevelEntity, SwitchEntity):
    """Measures every second while it is on, for ten minutes at most."""

    _attr_icon = "mdi:spirit-level"

    def __init__(self, coordinator: EasyLevelCoordinator) -> None:
        super().__init__(coordinator, "switch", "live")

    @property
    def available(self) -> bool:
        return True

    @property
    def is_on(self) -> bool:
        return self.coordinator.live

    async def async_turn_on(self, **kwargs: Any) -> None:
        self.coordinator.start_live()

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.stop_live()
