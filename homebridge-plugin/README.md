🌐 **EN** · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — the patent-pending AI Neural Control System (active radon protection + dew-point ventilation control).

# homebridge-ambientika

**Apple Home for Ambientika ventilation units**

This [Homebridge](https://homebridge.io) plugin brings Ambientika SMART and OFFICE into the Apple Home app. It works together with the [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): the bridge reads and controls the units, the plugin shows them in HomeKit.

## What you get in the Home app

Every unit of your Ambientika account appears by itself, as an air purifier with its room name:

| In the Home app | What it does |
|---|---|
| On / Off | Off is the operating mode Off. On returns to the last mode, Smart when there is none. |
| Automatic / Manual | Automatic is the SMART mode: the unit regulates itself with its sensors. Manual is heat recovery at the fan speed you choose. |
| Fan speed | Low, medium, high (33 / 66 / 100 %). Choosing a speed switches to manual heat recovery, because in SMART mode the unit chooses the speed itself. |
| Humidity, temperature, air quality | The values of the unit's sensors. |
| Filter | Shows when filter maintenance is due. |
| NeuraCell-X® | An accessory of its own with two sensors: radon protection active, ventilation paused by the dew-point control. |

**Coupled units:** a Slave runs with its zone Master. What you set on the tile of a Slave is sent to its Master.

**No Response:** shown while a unit or the bridge is offline, instead of values that are no longer true.

## Requirements

1. The units are **set up in the Ambientika app** and work there.
2. [Homebridge](https://homebridge.io) 1.6 or newer; 2.x works too.
3. The [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) and an MQTT broker are running.

## Installation

1. Open the Homebridge UI and go to **Plugins**.
2. Search for **homebridge-ambientika** and install it.
3. Enter the address of your MQTT broker in the settings of the plugin, with user name and password if your broker asks for them.
4. Restart Homebridge. The units appear in the Home app.

Without the UI: install the plugin with npm and add the platform to `config.json`:

```bash
npm install -g homebridge-ambientika
```

```json
{
  "platforms": [
    {
      "platform": "AmbientikaPlugin",
      "name": "Ambientika",
      "mqttHost": "localhost",
      "mqttPort": 1883,
      "mqttUsername": "",
      "mqttPassword": ""
    }
  ]
}
```

| Option | Default | Meaning |
|---|---|---|
| `mqttHost` | `localhost` | Host name or IP address of the MQTT broker |
| `mqttPort` | `1883` | Port of the MQTT broker |
| `mqttUsername`, `mqttPassword` | | Login of the MQTT broker; empty if it allows access without one |
| `topicPrefix` | `ambientika` | Topic prefix of the bridge; only change it if you changed it there |
| `discoveryPrefix` | `homeassistant` | Where the plugin reads the room names of new units (discovery prefix of the bridge) |

## Siri

Siri understands the usual commands, for example:

- "Hey Siri, turn off the ventilation."
- "Hey Siri, what is the humidity in the bedroom?"

## Google Home and Amazon Alexa

For Google Home and Amazon Alexa use [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): there the fan with its steps and the sensors are available. The Homebridge add-ons for Google and Alexa pass on only a part of an air purifier: `homebridge-alexa` on/off and the temperature, `homebridge-gsh` the temperature and the humidity.

## With the cloud or without

The Ambientika MQTT Bridge reads and controls the units through the Ambientika cloud, so it needs internet access.

For power users who want to be independent of our servers: the plugin works unchanged with the [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in its local mode (`HA_DISCOVERY_PROFILE=addon`). The units then talk directly to your home server, entirely without the cloud. In local mode, please use the tile of the Master for a coupled zone.

## Troubleshooting

| Problem | Solution |
|---|---|
| No unit appears | Check the address and the login of the MQTT broker in the settings of the plugin, and that the bridge is running. The Homebridge log shows `Connected to MQTT broker`. |
| A unit shows "No Response" | The unit or the bridge is offline. Check the unit in the Ambientika app and the log of the bridge. |
| A unit is called `Ambientika <serial>` | Its room name was not available when the unit was added. Rename it in the Home app. |

## License

MIT

*NeuraCell-X&reg; is a registered trademark of S&uuml;dwind / Ambientika. Patent pending.*
