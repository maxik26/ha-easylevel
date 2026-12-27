<img src="custom_components/easylevel/brand/icon.png" alt="" width="128">

# EasyLevel-Neigungssensor für Home Assistant

*[English version](README.en.md)*

Mit dieser **inoffiziellen** Integration siehst du in Home Assistant, ob dein Wohnmobil gerade steht und welche Seite du anheben musst. Sie liest den Neigungssensor **EasyLevel** von CaraTech direkt über Bluetooth, ohne Internet und ohne die EasyLevel-App. Sie ist ein privates Projekt und stammt nicht von CaraTech.

> **Frühe Version:** Bisher ist die Integration nur mit einem einzigen Sensor ausprobiert. [Was schon getestet ist](docs/tests.md)

**Inhalt:** [Was du brauchst](#was-du-brauchst) · [Installieren](#schritt-1-installieren) · [Einrichten](#schritt-2-einrichten) · [Einbaulage und Nullpunkt](#schritt-3-einbaulage-und-nullpunkt-prüfen) · [Benutzen](#benutzen) · [Karte fürs Dashboard](#karte-fürs-dashboard) · [Wenn etwas nicht klappt](#wenn-etwas-nicht-klappt) · [Aktualisieren und entfernen](#aktualisieren-und-entfernen)

## Was du brauchst

- einen Neigungssensor **EasyLevel** von CaraTech, nachgerüstet oder ab Werk eingebaut. Sein Bluetooth-Name beginnt mit **CARATI**.
- **Home Assistant 2026.10** oder neuer
- **Bluetooth** am Rechner, auf dem Home Assistant läuft, zum Beispiel an einem Raspberry Pi. Er muss nah genug am Sensor sein.

Ob Bluetooth läuft, siehst du unter **Einstellungen → Geräte & Dienste**: Dort muss es den Eintrag **Bluetooth** geben. Läuft Home Assistant bei dir in einem eigenen Docker-Container, musst du Bluetooth vorher dafür freigeben, siehe [Anleitung von Home Assistant](https://www.home-assistant.io/integrations/bluetooth/).

## Schritt 1: Installieren

Es gibt zwei Wege. Mit HACS ist es einfacher, und du bekommst neue Versionen angezeigt.

### Weg A: mit HACS (empfohlen)

[HACS](https://hacs.xyz/docs/use/) ist ein kostenloser Zusatz für Home Assistant, mit dem man Erweiterungen aus der Community installiert. Wenn du ihn noch nicht hast, richte ihn zuerst ein.

1. Klick auf diesen Knopf. Er öffnet das Projekt in deinem HACS:

   [![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxik26&repository=ha-easylevel&category=integration)

2. Bestätige, dass das Projekt zu HACS hinzugefügt werden soll.
3. Klick unten rechts auf **Herunterladen** und bestätige.
4. Starte Home Assistant neu: **Einstellungen → System**, dann oben rechts auf das Ein/Aus-Symbol und **Home Assistant neu starten**.

<details>
<summary>Der Knopf geht nicht? So fügst du das Projekt von Hand hinzu.</summary>

1. Öffne **HACS** in der Seitenleiste.
2. Klick oben rechts auf die drei Punkte und dann auf **Benutzerdefinierte Repositories** (englisch „Custom repositories“).
3. Trag als Adresse `https://github.com/maxik26/ha-easylevel` ein und wähle als Typ **Integration**.
4. Klick auf **Hinzufügen** und schließ das Fenster.
5. Such in HACS nach **EasyLevel**, öffne den Eintrag und mach oben bei Punkt 3 weiter.

</details>

### Weg B: von Hand

Dafür brauchst du Zugriff auf den Konfigurationsordner von Home Assistant, also den Ordner, in dem die Datei `configuration.yaml` liegt. Am einfachsten geht das mit der App **Samba share** oder **Studio Code Server**.

1. Lade das Projekt herunter: auf dieser Seite oben auf **Code** und dann auf **Download ZIP**.
2. Entpack die Datei. Darin liegt der Ordner `custom_components/easylevel`.
3. Leg im Konfigurationsordner den Ordner `custom_components` an, falls es ihn noch nicht gibt.
4. Kopier den Ordner `easylevel` dort hinein. Danach muss es so aussehen:

   ```
   configuration.yaml
   custom_components/
     easylevel/
       manifest.json
       ...
   ```

5. Starte Home Assistant neu: **Einstellungen → System**, dann oben rechts auf das Ein/Aus-Symbol und **Home Assistant neu starten**.

## Schritt 2: Einrichten

Der Sensor muss nicht gekoppelt werden, auch nicht in den Bluetooth-Einstellungen vom Handy.

1. **Schließ die EasyLevel-App auf allen Handys.** Der Sensor kann immer nur mit einem Gerät verbunden sein.
2. Öffne **Einstellungen → Geräte & Dienste**. Oben unter **Entdeckt** steht der Sensor. Klick dort auf **Hinzufügen** und bestätige.

   Steht er nicht da, klick unten rechts auf **Integration hinzufügen** und such nach **EasyLevel**, oder nimm diesen Knopf:

   [![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=easylevel)

## Schritt 3: Einbaulage und Nullpunkt prüfen

Der Sensor weiß nicht, wie herum er eingebaut ist. Prüf deshalb einmal, ob die Seiten stimmen:

1. Schalte **Live messen** ein. Die Werte kommen jetzt jede Sekunde.
2. Vergleiche mit der EasyLevel-App oder einer Wasserwaage, am besten wenn das Wohnmobil deutlich schief steht. Die App bekommt nur eine Verbindung, wenn **Live messen** wieder aus ist.
   - **Neigung längs:** positiv heißt, vorne ist höher.
   - **Neigung quer:** positiv heißt, links ist höher.
3. Stimmt etwas nicht, öffne **Einstellungen → Geräte & Dienste → EasyLevel**, klick auf das Zahnrad und wähle eine andere **Einbaulage**.
4. Stell das Wohnmobil mit einer Wasserwaage gerade hin und warte auf eine neue Messung. Drück dann beim Gerät auf **Jetzt als waagerecht speichern**. Das gleicht aus, wenn der Sensor nicht ganz gerade eingebaut ist.

## Benutzen

| Name | Was es macht | Entität |
|---|---|---|
| **Ausrichtung** | Sagt, welche Seite du anheben musst, zum Beispiel „Vorne links anheben“. Unter 0,5° steht dort „Steht gerade“. | `sensor.easylevel_leveling` |
| **Neigung quer** | Neigung nach links oder rechts in Grad. | `sensor.easylevel_roll` |
| **Neigung längs** | Neigung nach vorne oder hinten in Grad. | `sensor.easylevel_pitch` |
| **Live messen** | Misst jede Sekunde, zum Beispiel beim Auffahren auf Keile. Schaltet sich nach 10 Minuten selbst aus. | `switch.easylevel_live` |
| **Jetzt als waagerecht speichern** | Nimmt die letzte Messung als neuen Nullpunkt. | `button.easylevel_set_level` |
| **Batterie** | Ladung der Batterie im Sensor. | `sensor.easylevel_battery` |
| **Temperatur** | Temperatur im Sensor. | `sensor.easylevel_temperature` |

**Die Batterie wird geschont:** Normalerweise verbindet sich die Integration nur alle 30 Minuten für ein paar Sekunden. Zum Ausrichten schaltest du **Live messen** ein.

## Karte fürs Dashboard

1. Öffne dein Dashboard und klick oben rechts auf den Stift.
2. Klick auf **Karte hinzufügen** und wähle ganz unten **Manuell**.
3. Lösch den vorhandenen Text, füg das hier ein und speichere:

```yaml
type: vertical-stack
cards:
  - type: tile
    entity: sensor.easylevel_leveling
    name: Ausrichtung
  - type: horizontal-stack
    cards:
      - type: tile
        entity: sensor.easylevel_roll
        name: Quer
      - type: tile
        entity: sensor.easylevel_pitch
        name: Längs
  - type: tile
    entity: switch.easylevel_live
    name: Live messen
    features:
      - type: toggle
```

## Wenn etwas nicht klappt

**Home Assistant findet den Sensor nicht oder er antwortet nicht**
- Ist die EasyLevel-App auf allen Handys geschlossen?
- Gibt es unter **Einstellungen → Geräte & Dienste** den Eintrag **Bluetooth**?
- Steht der Rechner nah genug am Sensor? Metall und Möbel dazwischen schwächen Bluetooth stark.
- Ist die Batterie im Sensor leer?

**Es wird die falsche Seite angezeigt**
- Ändere die Einbaulage, siehe [Schritt 3](#schritt-3-einbaulage-und-nullpunkt-prüfen).

**Der Sensor hat eine neue Bluetooth-Adresse**
- Bei manchen Sensoren kann sich die Adresse ändern. Die Integration erkennt ihren Sensor dann an seiner Werkskalibrierung wieder und verwechselt ihn nicht mit dem eines Nachbarn. Das geht nicht bei allen Sensoren. Bleibt er dauerhaft weg, lösch die Integration und richte sie neu ein.

**Es klappt immer noch nicht**

[Schreib ein Issue](https://github.com/maxik26/ha-easylevel/issues) und beschreib, was passiert. Ein Protokoll hilft sehr: Öffne die Integration, klick auf die drei Punkte, aktiviere die **Debug-Protokollierung**, mach den Fehler noch einmal und schalte sie wieder aus. Dann lädt der Browser eine Datei herunter. Darin steht auch die Bluetooth-Adresse deines Sensors. Wenn du sie nicht zeigen willst, ersetz sie vorher.

## Aktualisieren und entfernen

**Aktualisieren:** HACS zeigt neue Versionen unter **Einstellungen** an. Nach dem Installieren Home Assistant neu starten. Ohne HACS ersetzt du den Ordner `easylevel` durch den neuen und startest neu. Einbaulage und Nullpunkt bleiben erhalten.

**Entfernen:** Lösch zuerst die Integration unter **Einstellungen → Geräte & Dienste**. Danach entfernst du sie in HACS oder löschst den Ordner `easylevel` und startest Home Assistant neu.

## Mehr

- [Was getestet ist](docs/tests.md)

Danke an [Libell](https://github.com/moggleif/libell): Von dieser freien App stammt das Wissen, wie die Daten des Sensors aufgebaut sind.

Das ist ein privates Projekt. Es gehört nicht zu CaraTech und wird von CaraTech weder unterstützt noch geprüft. EasyLevel und CaraTech sind Namen ihrer jeweiligen Inhaber. Benutzung auf eigene Gefahr.

**Lizenz:** [Apache 2.0](LICENSE). Kurz gesagt: Jeder darf die Integration kostenlos nutzen, weitergeben und verändern. Wer sie weitergibt, auch in veränderter Form, muss die Lizenz und den Verweis auf dieses Projekt aus der Datei [NOTICE](NOTICE) mitliefern und Änderungen kenntlich machen. Es gilt der Text der Lizenz.
