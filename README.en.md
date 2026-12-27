<img src="custom_components/easylevel/brand/icon.png" alt="" width="128">

# EasyLevel tilt sensor for Home Assistant

*[Deutsche Version](README.md)*

This **unofficial** integration shows in Home Assistant whether your motorhome is level and which side you have to raise. It reads the **EasyLevel** tilt sensor by CaraTech directly over Bluetooth, without internet and without the EasyLevel app. It is a private project and not made by CaraTech.

> **Early version:** So far the integration has been tried with one sensor only. [What has been tested](docs/tests.en.md)

**Contents:** [What you need](#what-you-need) · [Install](#step-1-install) · [Set up](#step-2-set-up) · [Mounting and zero point](#step-3-check-mounting-and-zero-point) · [Use](#use) · [Dashboard card](#dashboard-card) · [Troubleshooting](#troubleshooting) · [Update and remove](#update-and-remove)

## What you need

- an **EasyLevel** tilt sensor by CaraTech, retrofitted or built in by the manufacturer of the vehicle. Its Bluetooth name starts with **CARATI**.
- **Home Assistant 2026.10** or newer
- **Bluetooth** on the machine that runs Home Assistant, for example a Raspberry Pi. It has to be close enough to the sensor.

To see whether Bluetooth works, open **Settings → Devices & services**: there has to be an entry called **Bluetooth**. If you run Home Assistant in your own Docker container, you have to give it access to Bluetooth first, see the [Home Assistant instructions](https://www.home-assistant.io/integrations/bluetooth/).

## Step 1: Install

There are two ways. HACS is easier, and it tells you about new versions.

### Option A: with HACS (recommended)

[HACS](https://hacs.xyz/docs/use/) is a free add-on for Home Assistant that installs extensions from the community. If you do not have it yet, set it up first.

1. Click this button. It opens the project in your HACS:

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=maxik26&repository=ha-easylevel&category=integration)

2. Confirm that the project should be added to HACS.
3. Click **Download** at the bottom right and confirm.
4. Restart Home Assistant: **Settings → System**, then the power symbol at the top right and **Restart Home Assistant**.

<details>
<summary>The button does not work? Add the project by hand.</summary>

1. Open **HACS** in the sidebar.
2. Click the three dots at the top right, then **Custom repositories**.
3. Enter `https://github.com/maxik26/ha-easylevel` as the repository and choose **Integration** as the type.
4. Click **Add** and close the window.
5. Search for **EasyLevel** in HACS, open the entry and continue with step 3 above.

</details>

### Option B: by hand

You need access to the configuration folder of Home Assistant, which is the folder that contains `configuration.yaml`. The easiest way is the app **Samba share** or **Studio Code Server**.

1. Download the project: at the top of this page, click **Code** and then **Download ZIP**.
2. Unpack the file. It contains the folder `custom_components/easylevel`.
3. In the configuration folder, create the folder `custom_components` if it does not exist yet.
4. Copy the folder `easylevel` into it. The result has to look like this:

   ```
   configuration.yaml
   custom_components/
     easylevel/
       manifest.json
       ...
   ```

5. Restart Home Assistant: **Settings → System**, then the power symbol at the top right and **Restart Home Assistant**.

## Step 2: Set up

The sensor does not have to be paired, not even in the Bluetooth settings of your phone.

1. **Close the EasyLevel app on all phones.** The sensor can only be connected to one device at a time.
2. Open **Settings → Devices & services**. The sensor is at the top under **Discovered**. Click **Add** and confirm.

   If it is not there, click **Add integration** at the bottom right and search for **EasyLevel**, or use this button:

   [![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=easylevel)

## Step 3: Check mounting and zero point

The sensor does not know which way round it is mounted. So check once whether the sides are right:

1. Switch on **Live measurement**. The values now arrive every second.
2. Compare them with the EasyLevel app or a spirit level, ideally while the vehicle is clearly tilted. The app only gets a connection while **Live measurement** is off.
   - **Tilt front to back:** positive means the front is higher.
   - **Tilt side to side:** positive means the left side is higher.
3. If something is wrong, open **Settings → Devices & services → EasyLevel**, click the gear and choose another **Mounting**.
4. Level the vehicle with a spirit level and wait for a new measurement. Then press **Save current position as level** on the device page. This compensates for a sensor that is not mounted perfectly straight.

## Use

| Name | What it does | Entity |
|---|---|---|
| **Leveling** | Tells you which side to raise, for example "Raise the front left". Below 0.5° it says "Level". | `sensor.easylevel_leveling` |
| **Tilt side to side** | Tilt to the left or right in degrees. | `sensor.easylevel_roll` |
| **Tilt front to back** | Tilt to the front or rear in degrees. | `sensor.easylevel_pitch` |
| **Live measurement** | Measures every second, for example while you drive onto ramps. Switches itself off after 10 minutes. | `switch.easylevel_live` |
| **Save current position as level** | Uses the latest measurement as the new zero point. | `button.easylevel_set_level` |
| **Battery** | Charge of the battery in the sensor. | `sensor.easylevel_battery` |
| **Temperature** | Temperature in the sensor. | `sensor.easylevel_temperature` |

**The battery is spared:** Normally the integration connects only every 30 minutes for a few seconds. Switch on **Live measurement** when you level the vehicle.

## Dashboard card

1. Open your dashboard and click the pencil at the top right.
2. Click **Add card** and choose **Manual** at the very bottom.
3. Delete the existing text, paste this and save:

```yaml
type: vertical-stack
cards:
  - type: tile
    entity: sensor.easylevel_leveling
    name: Leveling
  - type: horizontal-stack
    cards:
      - type: tile
        entity: sensor.easylevel_roll
        name: Side to side
      - type: tile
        entity: sensor.easylevel_pitch
        name: Front to back
  - type: tile
    entity: switch.easylevel_live
    name: Live measurement
    features:
      - type: toggle
```

## Troubleshooting

**Home Assistant does not find the sensor, or it does not respond**
- Is the EasyLevel app closed on all phones?
- Is there an entry called **Bluetooth** under **Settings → Devices & services**?
- Is the machine close enough to the sensor? Metal and furniture in between weaken Bluetooth a lot.
- Is the battery in the sensor empty?

**The wrong side is shown**
- Change the mounting, see [step 3](#step-3-check-mounting-and-zero-point).

**The sensor has a new Bluetooth address**
- The address of some sensors can change. The integration then recognises its sensor by the factory calibration, and does not confuse it with the one of a neighbour. This does not work with every sensor. If yours stays away, delete the integration and set it up again.

**It still does not work**

[Open an issue](https://github.com/maxik26/ha-easylevel/issues) and describe what happens. A log helps a lot: open the integration, click the three dots, enable **debug logging**, repeat the problem and switch it off again. The browser then downloads a file. It also contains the Bluetooth address of your sensor. If you do not want to show it, replace it first.

## Update and remove

**Update:** HACS shows new versions under **Settings**. Restart Home Assistant after installing them. Without HACS, replace the folder `easylevel` with the new one and restart. Mounting and zero point are kept.

**Remove:** First delete the integration under **Settings → Devices & services**. Then remove it in HACS, or delete the folder `easylevel`, and restart Home Assistant.

## More

- [What has been tested](docs/tests.en.md)

Thanks to [Libell](https://github.com/moggleif/libell): the knowledge of how the data of the sensor is structured comes from this free app.

This is a private project. It is not affiliated with, endorsed by or supported by CaraTech. EasyLevel and CaraTech are names of their respective owners. Use it at your own risk.

**License:** [Apache 2.0](LICENSE). In short: anyone may use, share and modify the integration free of charge. Anyone who passes it on, modified or not, has to include the license and the reference to this project from the [NOTICE](NOTICE) file, and has to mark changes. The text of the license applies.
