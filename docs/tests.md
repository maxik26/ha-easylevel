# Was getestet ist

*[English version](tests.en.md) · [Zurück zur Anleitung](../README.md)*

## Mit einem echten Sensor

| Funktion | Stand |
|---|---|
| Batterie, Temperatur, regelmäßige Messung, Live-Messung | an einem echten Sensor getestet |
| Neigung längs | mit der EasyLevel-App verglichen, stimmt |
| Neigung quer | nur fast waagerecht verglichen, die Seite ist noch nicht sicher geprüft |
| Nullpunkt und andere Einbaulagen | nur mit einer Simulation getestet |
| Wiederfinden bei geänderter Bluetooth-Adresse | nur mit einer Simulation getestet |
| Bluetooth-Proxys | nicht getestet |

Getestet mit einem EasyLevel und Home Assistant 2026.12 auf einem Raspberry Pi 5.

Wenn du es mit deinem Sensor ausprobierst, [schreib bitte ein Issue](https://github.com/maxik26/ha-easylevel/issues): in welchem Fahrzeug er sitzt und was geklappt hat.

## Automatische Tests

Bei jeder Änderung laufen auf GitHub die Tests und die offizielle Prüfung von Home Assistant (hassfest). Die Tests benutzen einen nachgebauten Sensor.

So startest du sie selbst, mit Python 3.14:

```
pip install -r requirements_test.txt
pytest
```
