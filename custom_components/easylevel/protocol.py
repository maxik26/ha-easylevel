# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Data format of the EasyLevel box.

Based on Libell, https://github.com/moggleif/libell
Copyright (c) 2026 moggleif, MIT License, see the file NOTICE.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import atan2, degrees, hypot
import struct

Vector = tuple[float, float, float]


@dataclass(frozen=True)
class Status:
    """Battery, temperature and factory calibration."""

    battery: int
    temperature: float
    bias: Vector
    fingerprint: str | None = None


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def parse_status(data: bytes) -> Status | None:
    """Read the status packet, None if it is too short."""
    if len(data) < 8:
        return None
    firmware = struct.unpack_from("<b", data, 7)[0]
    battery = int(_clamp(int(struct.unpack_from("<H", data, 2)[0] * 0.1 - 200), 0, 100))
    if firmware < 32:
        temperature = float(int(struct.unpack_from("<b", data, 0)[0] / 16 + 25))
    else:
        temperature = struct.unpack_from("<h", data, 0)[0] / 100
    bias: Vector = (0, 0, 0)
    fingerprint = None
    if firmware >= 48 and len(data) >= 20:
        bias = struct.unpack_from("<3h", data, 8)
        # The calibration differs from box to box, so it tells two boxes apart.
        if any(data[8:20]):
            fingerprint = data[8:20].hex()
    return Status(battery, _clamp(temperature, -40, 80), bias, fingerprint)


def parse_accel(data: bytes, bias: Vector) -> Vector | None:
    """Acceleration without the calibration error, None if the packet is unusable."""
    if len(data) < 6:
        return None
    raw = struct.unpack_from("<3h", data, 0)
    if len(data) >= 18:  # old firmware sends the calibration here
        bias = struct.unpack_from("<3h", data, 12)
    vector = tuple(r - b for r, b in zip(raw, bias, strict=True))
    return vector if any(vector) else None  # type: ignore[return-value]


def angles(vector: Vector) -> tuple[float, float]:
    """Angles of the sensor axes X and Y in degrees."""
    x, y, z = vector
    return degrees(atan2(x, hypot(y, z))), degrees(atan2(y, hypot(x, z)))


def to_vehicle(x: float, y: float, rotation: str) -> tuple[float, float]:
    """Turn sensor axes into (roll, pitch), depending on how the box is mounted.

    Roll is positive if the left side is higher, pitch if the front is higher.
    """
    return {
        "0": (-x, y),
        "90": (-y, -x),
        "180": (x, -y),
        "270": (y, x),
    }[rotation]


LEVELING_STATES = [
    "level",
    "raise_front",
    "raise_rear",
    "raise_left",
    "raise_right",
    "raise_front_left",
    "raise_front_right",
    "raise_rear_left",
    "raise_rear_right",
]


def leveling_state(roll: float, pitch: float, tolerance: float) -> str:
    """Which side has to be raised."""
    parts = []
    if abs(pitch) >= tolerance:
        parts.append("rear" if pitch > 0 else "front")
    if abs(roll) >= tolerance:
        parts.append("right" if roll > 0 else "left")
    return "_".join(["raise", *parts]) if parts else "level"
