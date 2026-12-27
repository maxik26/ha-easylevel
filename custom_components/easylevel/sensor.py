# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Tilt, battery and temperature."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import DEGREE, PERCENTAGE, EntityCategory, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import LEVEL_TOLERANCE
from .coordinator import EasyLevelConfigEntry, EasyLevelCoordinator
from .entity import EasyLevelEntity
from .protocol import LEVELING_STATES, leveling_state

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class EasyLevelSensorDescription(SensorEntityDescription):
    """Description with a function for the value."""

    value_fn: Callable[[EasyLevelCoordinator], float | str]


SENSORS = (
    EasyLevelSensorDescription(
        key="leveling",
        icon="mdi:car-lifted-pickup",
        device_class=SensorDeviceClass.ENUM,
        options=LEVELING_STATES,
        value_fn=lambda c: leveling_state(*c.tilt, LEVEL_TOLERANCE),
    ),
    EasyLevelSensorDescription(
        key="roll",
        icon="mdi:arrow-left-right",
        native_unit_of_measurement=DEGREE,
        suggested_display_precision=1,
        value_fn=lambda c: round(c.tilt[0], 1) + 0.0,
    ),
    EasyLevelSensorDescription(
        key="pitch",
        icon="mdi:arrow-up-down",
        native_unit_of_measurement=DEGREE,
        suggested_display_precision=1,
        value_fn=lambda c: round(c.tilt[1], 1) + 0.0,
    ),
    EasyLevelSensorDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=PERCENTAGE,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda c: c.data.battery,
    ),
    EasyLevelSensorDescription(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        entity_category=EntityCategory.DIAGNOSTIC,
        suggested_display_precision=1,
        value_fn=lambda c: c.data.temperature,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EasyLevelConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Create the sensors."""
    async_add_entities(EasyLevelSensor(entry.runtime_data, d) for d in SENSORS)


class EasyLevelSensor(EasyLevelEntity, SensorEntity):
    """One value of the box."""

    entity_description: EasyLevelSensorDescription

    def __init__(
        self, coordinator: EasyLevelCoordinator, description: EasyLevelSensorDescription
    ) -> None:
        super().__init__(coordinator, "sensor", description.key)
        self.entity_description = description

    @property
    def native_value(self) -> float | str:
        return self.entity_description.value_fn(self.coordinator)
