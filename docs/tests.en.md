# What has been tested

*[Deutsche Version](tests.md) · [Back to the instructions](../README.en.md)*

## With a real sensor

| Function | Status |
|---|---|
| Battery, temperature, regular measurement, live measurement | tested on a real sensor |
| Tilt front to back | compared with the EasyLevel app, correct |
| Tilt side to side | only compared while almost level, the side has not been confirmed yet |
| Zero point and other mountings | only tested against a simulation |
| Finding the sensor after its Bluetooth address has changed | only tested against a simulation |
| Bluetooth proxies | not tested |

Tested with one EasyLevel and Home Assistant 2026.12 on a Raspberry Pi 5.

If you try it with your sensor, please [open an issue](https://github.com/maxik26/ha-easylevel/issues) and tell us which vehicle it is in and what worked.

## Automated tests

On every change, GitHub runs the tests and the official Home Assistant check (hassfest). The tests use a simulated sensor.

To run them yourself with Python 3.14:

```
pip install -r requirements_test.txt
pytest
```
