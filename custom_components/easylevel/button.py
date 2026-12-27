# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Button: save the current position as level."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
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
    """Create the button."""
    async_add_entities([EasyLevelSetLevelButton(entry.runtime_data)])


class EasyLevelSetLevelButton(EasyLevelEntity, ButtonEntity):
    """Sets the zero point."""

    _attr_icon = "mdi:format-vertical-align-center"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: EasyLevelCoordinator) -> None:
        super().__init__(coordinator, "button", "set_level")

    async def async_press(self) -> None:
        self.coordinator.set_level()
