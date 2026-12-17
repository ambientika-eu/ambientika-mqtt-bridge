🌐 **EN** · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; the patent-pending AI Neural Control System (active radon protection + dew-point ventilation control).

# Ambientika – Loxone Integration Guide

This guide explains how to connect Ambientika SMART and OFFICE units to a **Loxone Miniserver** using the [Ambientika MQTT Bridge](../../README.md) and the MQTT plugin of Loxone Config.

> **If you used an earlier version of this guide:** the topics it listed for single values (such as `.../humidity` or `.../filter_alarm`) and the modes `ManualLow`, `ManualMedium`, `ManualHigh`, `Standby`, `Away` and `Boost` do not exist. The bridge publishes all values of a unit together, as one JSON message on `ambientika/<serial>/state`. Please set up the inputs and outputs as described below.

## The fast way: ready-made templates

The [Ambientika Gateway](../../gateway/README.md) generates the templates for Loxone Config for your units: Virtual HTTP Inputs for all values and Virtual Outputs for all commands, with the address already filled in. You import two files per unit. It works with every Miniserver, also without the MQTT plugin, and without its limit of 16 subscriptions.

Start it with `docker compose --profile gateway up -d --build`, open `http://<server>:8099` and download the templates there. The rest of this guide describes the manual way with the MQTT plugin.

## Architecture

```
Ambientika units (Wi-Fi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / home server, always on)
        |
        v
MQTT broker             (e.g. Mosquitto, can run on the same machine)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

The bridge reads and controls the units through the Ambientika cloud, so it needs internet access. No cables to the units are required. It also works entirely without the cloud, see [Without the cloud](#local).

## Prerequisites

1. The units are **set up in the Ambientika app** and work there.
2. The **Ambientika MQTT Bridge** and an **MQTT broker** are running, see the Quick Start in the [main README](../../README.md). The compose file there starts both.
3. A **Loxone Miniserver that supports the MQTT plugin**. The Miniserver Gen. 1 does not, see the [Loxone documentation](https://www.loxone.com/enen/kb/mqtt/).
4. A version of **Loxone Config** that contains the MQTT plugin.

The plugin connects to one broker and allows **16 subscriptions and 16 publishes** per Miniserver. One subscription per unit is enough, because all values arrive in one message.

### Serial number

In all topics below, replace `<serial>` with the serial number of your unit. The bridge prints the serial numbers in its log at start-up (`docker compose logs ambientika-bridge`). `ambientika` is the default prefix (`MQTT_TOPIC_PREFIX`).

### Units that are coupled

Units of one zone run together with their **Master**. For a zone, subscribe to the Master and send commands to the Master only; the Slaves follow.

---

## Step 1: Add the MQTT plugin

1. Open **Loxone Config** and connect to your Miniserver.
2. Add the **MQTT** plugin under **Network Periphery**.
3. Enter the settings:

| Setting | Value |
|---------|-------|
| Broker address | IP address of your MQTT broker, e.g. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | any name that no other MQTT client uses, e.g. `loxone-miniserver` |
| Username / Password | as set up in your broker; empty if it allows anonymous access |

4. Save to the Miniserver and check the plugin's **Onlinestatus**.

---

## Step 2: Receive the values

Create one **Subscription** under the plugin for each unit (for a zone: the Master):

| Object | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

It delivers a text like this (shortened):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Numbers: Command Recognition block

Connect the subscription to the text input **T** of a **Command Recognition** block, one block per value. Enter this pattern in its properties:

| Value | Command Recognition | Result |
|-------|---------------------|--------|
| Temperature | `\i"temperature": \i\v` | °C |
| Humidity | `\i"humidity": \i\v` | % |
| Operating mode | `\i"operating_mode_num": \i\v` | 0 - 11, see the table in step 3 |
| Fan speed | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Air quality | `\i"air_quality_num": \i\v` | 4 = very good, 3 = good, 2 = medium, 1 = poor, 0 = bad |
| Filter | `\i"filter_status_num": \i\v` | 0 = good, 1 = medium, 2 = bad (filter maintenance due) |

Please keep the quotation marks, the colon and the space after it exactly as shown.

A field is `null` while there is no number for it, for example `fan_speed_num` while the unit runs on its own night step.

### 2.2 - Yes/no values: Status block

Command Recognition reads numbers, not `true` and `false`. Connect the subscription to an input of a **Status** block instead and use the operator `*=` (contains):

| Condition | Status value |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| otherwise | 0 |

The output **Val** is then 1 while the humidity alarm is active. The same works for every text in the message, e.g. `"fan_speed": "Night"`.

### 2.3 - Is the bridge running? (optional)

| Object | Topic | Text |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Evaluate the text with a Status block (I1 `==` `online`).

---

## Step 3: Send commands

Create a **Publish** under the plugin for each command:

| Command | Topic | Accepted texts |
|--------|-------|----------------|
| Operating mode | `ambientika/<serial>/set/operating_mode` | see the table below |
| Fan speed | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Humidity level | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Light sensor | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Filter reset | `ambientika/<serial>/set/reset_filter` | any text, e.g. `1` |

The text is sent as it is, without quotation marks. Upper and lower case matter.

In `Smart` and `Auto` the unit chooses the fan speed itself. To set a fan speed from Loxone, use it together with `ManualHeatRecovery`.

### Operating modes

| `operating_mode_num` | Text to send | Meaning |
|---|---|---|
| 0 | `Smart` | SMART mode, the unit regulates itself with its sensors (recommended) |
| 1 | `Auto` | Automatic mode |
| 2 | `ManualHeatRecovery` | Heat recovery at the chosen fan speed |
| 3 | `Night` | Night mode |
| 4 | `AwayHome` | Away mode |
| 5 | `Surveillance` | Monitoring mode |
| 6 | `TimedExpulsion` | Extraction for 20 minutes, then back to the previous mode |
| 7 | `Expulsion` | Continuous extraction |
| 8 | `Intake` | Continuous supply air |
| 9 | `MasterSlaveFlow` | Constant air flow from Master to Slave |
| 10 | `SlaveMasterFlow` | Constant air flow from Slave to Master |
| 11 | `Off` | Off |

### From a number to the text: Status block

Loxone blocks usually work with numbers, the bridge expects a text. A **Status** block translates: connect its text output **Txt** to the Publish. Example with a **Radio Buttons** block for the app:

| Condition | Status text |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Several values in one command

Mode and fan speed can also be sent together, as a JSON object to the topic `ambientika/<serial>/set`. This needs only one Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Step 4: Examples

In SMART mode the units regulate themselves. Loxone is best used for what the units cannot know.

**Extraction in the bathroom at the push of a button**

    [Push button] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

The unit extracts for 20 minutes and then returns to its previous mode by itself.

**Night and day**

    [Night] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Day] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Filter maintenance as a notification**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Notification]

Please do not connect received values straight back to a Publish of the same unit, otherwise Loxone overwrites changes made in the app or with the remote control.

---

<a id="local"></a>
## Without the cloud (for power users)

Everything in this guide also works **entirely without the Ambientika cloud**, independently of our servers: with the [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in its local mode. The units then talk directly to your home server.

1. Set up the units once in the Ambientika app, including zones, Master and Slave.
2. Create the file `.env` from `env.local.example.txt` in the folder of the Local App and add this line: `HA_DISCOVERY_PROFILE=addon`
3. Stop the MQTT Bridge and start the Local App in local mode instead: `docker compose -f docker-compose.local.yml up -d --build`
4. Redirect the units to your home server, as described here: [Local operating mode without the server](https://github.com/ambientika-eu/ambientika-local-app/blob/main/README_LOCAL_CLOUDLESS.md)

The local bridge then uses the same topics, values and commands as in this guide. There are three differences:

- Send mode and fan speed separately; the combined JSON command is not available.
- The NeuraCell-X&reg; status is on this topic, without the field `override_active`: `ambientika/neuracell/addon_state`
- The units receive no outdoor weather data from the server.

---

## NeuraCell-X&reg;

With an Ambientika radon meter or the Taupunktsteuerung (dew-point controller), NeuraCell-X&reg; (patent pending) publishes its status as JSON. Create a **Subscription** with the topic `ambientika/neuracell/state`:

| Value | Block | Pattern or condition |
|-------|-------|----------------------|
| Radon protection active | Status | I1 `*=` `"radon_protection": true` |
| Ventilation paused, air too humid | Status | I1 `*=` `"dewpoint_block": true` |
| Any protection active | Status | I1 `*=` `"override_active": true` |
| Radon level in Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Dew point indoor in °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Dew point outdoor in °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

While radon protection is active, NeuraCell-X&reg; controls the fans so that an overpressure zone builds up in the room. Mode changes sent during this time are applied once the protection ends (a timed extraction is not carried over).

*NeuraCell-X&reg; is a registered trademark of S&uuml;dwind / Ambientika. Patent pending.*

---

## Good to know

- **Delay:** the bridge reads the units every 30 seconds (`POLL_INTERVAL`), and Loxone evaluates a subscription every 2 seconds at most. A change made in the app therefore appears in Loxone after a short while.
- **No retained commands:** the broker would deliver a retained command again at every start of the bridge. Leave *retain* off for the topics under `/set`.
- **Names in Loxone Config** can differ slightly between versions and languages.

## Troubleshooting

| Problem | Solution |
|---------|----------|
| The plugin is not online | Check IP address, port, user name and password of the broker, and that the Client ID is used only once |
| The subscription stays empty | Compare the serial number in the topic with the bridge log; check that the bridge is running |
| The text arrives, but Command Recognition shows 0 | Compare the pattern with the table, including the space after the colon |
| A command has no effect | The bridge log shows `Command received` with the text that arrived. If the line is missing, check the topic; if it is followed by `Invalid value`, check the spelling |
| A coupled unit does not follow | Send the command to the Master of the zone |

To see what the bridge publishes, independently of Loxone:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

All topics, values and settings: [main README](../../README.md#mqtt-topics)
