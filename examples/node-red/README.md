🌐 **EN** · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; the patent-pending AI Neural Control System (active radon protection + dew-point ventilation control).

# Ambientika – Node-RED flow

This folder contains a Node-RED flow to import. It shows the values of your Ambientika units and controls them through the [Ambientika MQTT Bridge](../../README.md).

## Prerequisites

1. The units are **set up in the Ambientika app** and work there.
2. The **Ambientika MQTT Bridge** and an **MQTT broker** are running, see the Quick Start in the [main README](../../README.md). The compose file there starts both.
3. **Node-RED** is installed (stand-alone, as a Home Assistant add-on or on a Raspberry Pi).

## Import the flow

1. Open Node-RED in the browser (usually `http://localhost:1880`).
2. Menu at the top right → **Import**.
3. Choose the file [`ambientika-flow.json`](ambientika-flow.json) or paste its content.
4. Double-click the node **Local MQTT Broker** and enter the address of your broker, with its login if it has one.
5. Click **Deploy**.

## What the flow contains

| Part | What it does |
|---|---|
| Values of the units | Reads `ambientika/+/state` and shows mode, fan speed, temperature, humidity, air quality and filter of every unit in the debug sidebar. |
| Which unit the buttons command | The first Master that reports. To choose another unit, enter its serial number in the node **Use this unit** and press its button. For a coupled zone, choose the Master. |
| Operating mode | Buttons for Smart (recommended), Auto, Night, extraction for 20 minutes and Off. |
| Fan speed | Low, Medium, High. Sent together with manual heat recovery, because in Smart and Auto the unit chooses the fan speed itself. |
| Humidity level | Dry, Normal, Moist: the threshold of the unit's humidity sensor. |
| Schedule | Example: Night mode at 22:00, Smart mode at 07:00. Change the times in the two inject nodes. |
| Filter maintenance | One notification when the filter maintenance of a unit becomes due. |
| Offline | A notification when a unit or the bridge goes offline, and when it is back. |
| NeuraCell-X&reg; | Status of radon protection and dew-point control, with an alert when one of them starts. |

## MQTT topics the flow uses

| Topic | Direction | Content |
|---|---|---|
| `ambientika/<serial>/state` | in | all values of a unit (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | in | `online` / `offline` |
| `ambientika/neuracell/state` | in | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | out | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | out | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | out | `Dry`, `Normal`, `Moist` |

All topics, values and settings: [main README](../../README.md#mqtt-topics)

## Notifications on your phone

The notifications end in a debug node. Connect their output to a node for Telegram, Pushover or e-mail (for example `node-red-contrib-telegrambot`) to receive them on your phone.

## With the cloud or without

The Ambientika MQTT Bridge reads and controls the units through the Ambientika cloud, so it needs internet access.

For power users who want to be independent of our servers: the flow works unchanged with the [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in its local mode (`HA_DISCOVERY_PROFILE=addon`). The units then talk directly to your home server, entirely without the cloud.

## License

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; is a registered trademark of S&uuml;dwind / Ambientika. Patent pending.*
