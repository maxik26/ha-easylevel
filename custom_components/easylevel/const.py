# Copyright 2026 maxik26, https://github.com/maxik26/ha-easylevel
# SPDX-License-Identifier: Apache-2.0

"""Constants for the EasyLevel tilt sensor."""

from datetime import timedelta

DOMAIN = "easylevel"
NAME_PREFIX = "CARATI"

ACCEL_UUID = "faf52c21-5078-11e9-b475-0800200c9a66"
STATUS_UUID = "faf52c22-5078-11e9-b475-0800200c9a66"

# The box runs on a coin cell: measure rarely, and live only on request.
POLL_INTERVAL = timedelta(minutes=30)
RETRY_SECONDS = 300.0
MEASURE_SECONDS = 3.0
LIVE_SECONDS = 600
LIVE_STEP_SECONDS = 1.0
RECONNECT_SECONDS = 3.0

# Below this angle, the vehicle counts as level.
LEVEL_TOLERANCE = 0.5

CONF_FINGERPRINT = "fingerprint"
CONF_ROTATION = "rotation"
CONF_ZERO_X = "zero_x"
CONF_ZERO_Y = "zero_y"
ROTATIONS = ["0", "90", "180", "270"]
