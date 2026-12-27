# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Common base of the entities."""

from __future__ import annotations

from homeassistant.const import CONF_ADDRESS
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EasyLevelCoordinator


class EasyLevelEntity(CoordinatorEntity[EasyLevelCoordinator]):
    """Entity of the EasyLevel box."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: EasyLevelCoordinator, platform: str, key: str) -> None:
        super().__init__(coordinator)
        # The address can change, the ID of the config entry stays.
        box = coordinator.config_entry.unique_id
        self.entity_id = f"{platform}.easylevel_{key}"
        self._attr_translation_key = key
        self._attr_unique_id = f"{box}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, box)},
            connections={(CONNECTION_BLUETOOTH, coordinator.config_entry.data[CONF_ADDRESS])},
            manufacturer="CaraTech",
            model="EasyLevel",
            name="EasyLevel",
        )
