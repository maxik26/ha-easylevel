# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Measuring over Bluetooth: briefly every 30 minutes, or live on request."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
import logging

from bleak.exc import BleakError
from bleak_retry_connector import BleakClientWithServiceCache, establish_connection

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    ACCEL_UUID,
    CONF_FINGERPRINT,
    CONF_ROTATION,
    CONF_ZERO_X,
    CONF_ZERO_Y,
    DOMAIN,
    LIVE_SECONDS,
    LIVE_STEP_SECONDS,
    MEASURE_SECONDS,
    POLL_INTERVAL,
    RECONNECT_SECONDS,
    RETRY_SECONDS,
    STATUS_UUID,
)
from .protocol import Status, Vector, angles, parse_accel, parse_status, to_vehicle

_LOGGER = logging.getLogger(__name__)

type EasyLevelConfigEntry = ConfigEntry[EasyLevelCoordinator]

ERRORS = (BleakError, TimeoutError)


def _failed(key: str, err: Exception | None = None) -> UpdateFailed:
    """Error with a translated message."""
    return UpdateFailed(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders={"error": str(err) or type(err).__name__} if err else None,
        retry_after=RETRY_SECONDS,
    )


@dataclass(frozen=True)
class Reading:
    """One measurement, angles still along the axes of the sensor."""

    x: float
    y: float
    battery: int
    temperature: float


class EasyLevelCoordinator(DataUpdateCoordinator[Reading]):
    """Keeps the latest measurement and runs the live measurement."""

    config_entry: EasyLevelConfigEntry

    def __init__(self, hass: HomeAssistant, entry: EasyLevelConfigEntry) -> None:
        super().__init__(
            hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=POLL_INTERVAL
        )
        self._lock = asyncio.Lock()
        self._live_task: asyncio.Task[None] | None = None

    # --- Values for the entities -------------------------------------------------------

    @property
    def tilt(self) -> tuple[float, float]:
        """(roll, pitch) in degrees, with mounting and own zero point."""
        options = self.config_entry.options
        return to_vehicle(
            self.data.x - options.get(CONF_ZERO_X, 0.0),
            self.data.y - options.get(CONF_ZERO_Y, 0.0),
            options.get(CONF_ROTATION, "0"),
        )

    def set_level(self) -> None:
        """Save the current position as level."""
        self.hass.config_entries.async_update_entry(
            self.config_entry,
            options={
                **self.config_entry.options,
                CONF_ZERO_X: round(self.data.x, 3),
                CONF_ZERO_Y: round(self.data.y, 3),
            },
        )

    # --- Connection --------------------------------------------------------------------

    def _addresses(self) -> list[str]:
        """The known address, then other boxes that could be ours at a new address."""
        data = self.config_entry.data
        known = [data[CONF_ADDRESS]]
        if not data.get(CONF_FINGERPRINT):
            return known
        taken = {
            entry.data[CONF_ADDRESS] for entry in self.hass.config_entries.async_entries(DOMAIN)
        }
        return known + [
            info.address
            for info in bluetooth.async_discovered_service_info(self.hass, connectable=True)
            if info.name == data.get(CONF_NAME) and info.address not in taken
        ]

    async def _connect(self) -> tuple[BleakClientWithServiceCache, Status]:
        """Connect to our box, also if its address has changed."""
        data = self.config_entry.data
        failure = _failed("out_of_range")
        for address in self._addresses():
            device = bluetooth.async_ble_device_from_address(self.hass, address, connectable=True)
            if device is None:
                continue
            client: BleakClientWithServiceCache | None = None
            ours = False
            try:
                client = await establish_connection(
                    BleakClientWithServiceCache, device, device.name or address, max_attempts=3
                )
                status = parse_status(bytes(await client.read_gatt_char(STATUS_UUID)))
                if status is None:
                    failure = _failed("unknown_data")
                    continue
                ours = address == data[CONF_ADDRESS] or (
                    status.fingerprint == data[CONF_FINGERPRINT]
                )
                if ours:
                    self._remember(address, device.name, status)
                    return client, status
            except ERRORS as err:
                failure = _failed("unreachable", err)
            finally:
                if client is not None and not ours:
                    await client.disconnect()
        raise failure

    def _remember(self, address: str, name: str | None, status: Status) -> None:
        """Keep what is needed to find the box again at another address."""
        old = self.config_entry.data
        new = {
            **old,
            CONF_ADDRESS: address,
            CONF_NAME: name or old.get(CONF_NAME),
            CONF_FINGERPRINT: status.fingerprint,
        }
        if new != old:
            self.hass.config_entries.async_update_entry(self.config_entry, data=new)

    @asynccontextmanager
    async def _session(self) -> AsyncIterator[tuple[Status, list[Vector]]]:
        """Connect, collect measurements, and always disconnect afterwards."""
        async with self._lock:
            client, status = await self._connect()
            samples: list[Vector] = []

            def on_accel(_: object, data: bytearray) -> None:
                if (vector := parse_accel(bytes(data), status.bias)) is not None:
                    samples.append(vector)

            try:
                await client.start_notify(ACCEL_UUID, on_accel)
                yield status, samples
            finally:
                await client.disconnect()

    # --- Single measurement ------------------------------------------------------------

    async def _async_update_data(self) -> Reading:
        if self.live:
            return self.data
        try:
            async with self._session() as (status, samples):
                await asyncio.sleep(MEASURE_SECONDS)
                return self._reading(status, samples)
        except ERRORS as err:
            raise _failed("unreachable", err) from err

    @staticmethod
    def _reading(status: Status, samples: list[Vector]) -> Reading:
        if not samples:
            raise _failed("no_data")
        count = len(samples)
        x, y = angles(tuple(sum(axis) / count for axis in zip(*samples, strict=True)))
        return Reading(x, y, status.battery, status.temperature)

    # --- Live measurement --------------------------------------------------------------

    @property
    def live(self) -> bool:
        """Whether the live measurement is running."""
        return self._live_task is not None

    def start_live(self) -> None:
        """Measure live. Ends by itself after ten minutes."""
        if self._live_task is None:
            self._live_task = self.config_entry.async_create_background_task(
                self.hass, self._run_live(), f"{DOMAIN} live"
            )
            self.async_update_listeners()

    async def stop_live(self) -> None:
        """End the live measurement and release the connection."""
        if (task := self._live_task) is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)

    async def _run_live(self) -> None:
        end = self.hass.loop.time() + LIVE_SECONDS
        try:
            while self.hass.loop.time() < end:
                try:
                    async with self._session() as (status, samples):
                        while self.hass.loop.time() < end:
                            await asyncio.sleep(LIVE_STEP_SECONDS)
                            recent, samples[:] = samples[:], []
                            self.async_set_updated_data(self._reading(status, recent))
                except (*ERRORS, UpdateFailed) as err:
                    _LOGGER.debug("Live measurement interrupted: %s", err)
                    await asyncio.sleep(RECONNECT_SECONDS)
        finally:
            self._live_task = None
            self.async_update_listeners()
