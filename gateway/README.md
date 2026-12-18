🌐 **EN** · [DE](README.de.md)

# Ambientika Gateway

**Ready-made connections for Ambientika SMART and OFFICE: Loxone, openHAB and KNX.**

The gateway is a small service for your home server (Raspberry Pi, NAS, mini PC). It reads the values of the
[Ambientika MQTT Bridge](../README.md) from your MQTT broker and offers them the way each system needs them.
Its start page, `http://<your server>:8099`, lists your units and holds everything to download. The page is
available in 12 languages.

| System | What you get |
|---|---|
| **Loxone** | Two templates per unit for Loxone Config (Virtual HTTP Inputs and Virtual Outputs), with the address already filled in. Works with every Miniserver, also without the MQTT plugin. |
| **openHAB** | The files `ambientika.things`, `ambientika.items` and `ambientika.sitemap` for your units, with their room names. |
| **KNX** | Every unit as group addresses on your KNX bus, through a KNX IP interface or router, with a file of the addresses for the ETS. |
| **Anything else** | All values as JSON, and commands by HTTP. |

```
Ambientika units ── Ambientika cloud ── MQTT Bridge ──┐
                                                      ├── MQTT broker ── Gateway ──┬── Loxone Miniserver (HTTP)
Ambientika units ── Local App, local mode ────────────┘                            ├── openHAB (files)
                                                                                   └── KNX bus (KNXnet/IP)
```

## Start

The gateway is part of the `docker-compose.yaml` of this repository, as the profile `gateway`:

```bash
git clone https://github.com/ambientika-eu/ambientika-mqtt-bridge.git
cd ambientika-mqtt-bridge
cp .env.example .env          # enter the e-mail address and password of the Ambientika app
docker compose --profile gateway up -d --build
```

Then open `http://<your server>:8099`. Use the address of the server in your network there, not `localhost`: the
address you open the page with is the one written into the Loxone templates.

The image is published as `ghcr.io/ambientika-eu/ambientika-gateway` (amd64 and arm64); `--build` builds it from this
folder instead. If the bridge and a broker already run, start the gateway alone (no repository needed):

```bash
docker run -d --name ambientika-gateway --restart unless-stopped -p 8099:8099 \
  -e MQTT_HOST=192.168.1.10 -v ambientika_gateway_data:/data \
  ghcr.io/ambientika-eu/ambientika-gateway:latest
```

Without Docker: `pip install -r gateway/requirements.txt`, then `MQTT_HOST=<broker> python gateway/ambientika_gateway.py`.

## Loxone

1. On the start page choose **Inputs** and **Outputs** for a unit. You get `VI_Ambientika_<room>.xml` and
   `VO_Ambientika_<room>.xml`.
2. In Loxone Config select **Virtual Inputs**, open the templates for HTTP devices and import the `VI_` file.
   Select **Virtual Outputs**, open the device templates and import the `VO_` file.
3. Add both from the templates to your project and save it to the Miniserver.

Inputs (read every 30 seconds):

| Input | Values |
|---|---|
| Online, Master | 1 = yes, 0 = no |
| Temperature, Humidity | value of the unit's sensor; "mean" is the average over 30 minutes |
| Air quality | 4 = very good, 3 = good, 2 = medium, 1 = poor, 0 = bad |
| Operating mode | 0 Smart, 1 Auto, 2 ManualHeatRecovery, 3 Night, 4 AwayHome, 5 Surveillance, 6 TimedExpulsion, 7 Expulsion, 8 Intake, 9 MasterSlaveFlow, 10 SlaveMasterFlow, 11 Off |
| Fan speed | 1 = low, 2 = medium, 3 = high |
| Humidity level | 0 = Dry, 1 = Normal, 2 = Moist |
| Light sensor | 0 = not available, 1 = off, 2 = low, 3 = medium |
| Filter | 0 = good, 1 = medium, 2 = maintenance due |
| Humidity alarm, Night | 1 = active |

Outputs:

| Output | What it does |
|---|---|
| Operating mode (0-11), analogue | sets the operating mode with the number from the table above |
| Fan speed (1-3), analogue | sets the fan speed. In Smart and Auto the unit chooses the speed itself. |
| Manual (0-3), analogue | 0 = off, 1 to 3 = heat recovery with this fan speed |
| Humidity level (0-2), Light sensor (1-3), analogue | set the two thresholds |
| Operating mode: Smart, Auto, Night, AwayHome, Surveillance, TimedExpulsion, Off | one push button each |
| Filter reset | resets the filter indicator after maintenance |

A coupled Slave runs with the Master of its zone: what you send to a Slave goes to its Master. The template
`VI_Ambientika_NeuraCell-X.xml` adds radon protection, dew-point block and the radon value.

## openHAB

1. Install the **MQTT binding** and the **JSONPath transformation** in openHAB.
2. Download the three files from the start page and copy them: `ambientika.things` into `conf/things`,
   `ambientika.items` into `conf/items`, `ambientika.sitemap` into `conf/sitemaps`.
3. If your broker asks for a user name and password, enter the password in `ambientika.things` (`CHANGE_ME`).

The things file names the broker by the address you opened the start page with. Another address:
`http://<your server>:8099/openhab/ambientika.things?broker=<address of the broker>`. When a unit is added, download
the files again.

## KNX

Switch the KNX interface on in `.env` and start the gateway again:

```
KNX_ENABLED=true
KNX_GATEWAY_IP=192.168.1.20      # address of your KNX IP interface or router
```

The start page then lists the group addresses of every unit and offers them as a file for the ETS
(**Group Addresses → Import**, format CSV 1/1, separator semicolon). Link the addresses to your push buttons,
displays and logic in the ETS as usual.

Every unit gets a block of 20 addresses in the main group 5 (`KNX_MAIN_GROUP`): the first unit `5/0/1` to
`5/0/20`, the second `5/0/21` to `5/0/40`, twelve units per middle group. The blocks are stored, so the
addresses stay the same.

| Address in the block | Function | Type | Direction |
|---|---|---|---|
| 1 / 2 | On / Off, status | 1.001 | write / read |
| 3 / 4 | Operating mode (0-11), status | 5.010 | write / read |
| 5 / 6 | Fan speed (1-3), status | 5.010 | write / read |
| 7 | Manual (0-3): 0 = off, 1 to 3 = heat recovery with this fan speed | 5.010 | write |
| 8 | Temperature | 9.001 | read |
| 9 | Humidity | 9.007 | read |
| 10 | Air quality (0-4) | 5.010 | read |
| 11 | Filter maintenance due | 1.005 | read |
| 12 | Humidity alarm | 1.005 | read |
| 13 | Online | 1.011 | read |
| 14 | Filter reset | 1.017 | write |
| 15 / 16 | Humidity level (0-2), status | 5.010 | write / read |
| 17, 18, 19 | Operating mode Smart, Night, AwayHome (send 1) | 1.017 | write |

NeuraCell-X®: `5/0/241` radon protection active, `5/0/242` dew-point block active, `5/0/243` radon value in Bq/m³ (7.001).

Status values are sent when they change, once an hour (`KNX_RESEND_MINUTES`), and on a read request.

Connection: with `KNX_GATEWAY_IP` the gateway opens a KNXnet/IP tunnel to this interface. In the Docker network of
the compose file the answer of the interface has to find its way back, which `KNX_ROUTE_BACK=true` (the default
there) takes care of. For KNXnet/IP routing (`KNX_CONNECTION=routing`) or the automatic search for an interface
(no `KNX_GATEWAY_IP`) the container needs the network of the host: add `network_mode: host` to the service and set
`MQTT_HOST=127.0.0.1`.

## HTTP

| Address | Answer |
|---|---|
| `/api/units` | all units with name, role, values and the state of the bridge, as JSON |
| `/api/units/<serial>` | one unit |
| `/api/units/<serial>/set?operating_mode=Night` | a command; several at once with `&` |
| `/loxone/<serial>/state` | the values as `key=value` lines |
| `/loxone/<serial>/set?fan_speed=2` | the same commands, answer `OK` |
| `/health` | `ok` while the MQTT broker is connected |

Commands: `operating_mode` (name or 0-11), `fan_speed` (`Low`, `Medium`, `High` or 1-3), `manual` (0-3), `running`
(0 = off, 1 = back to the last operating mode), `humidity_level` (`Dry`, `Normal`, `Moist` or 0-2),
`light_sensor_level` (`Off`, `Low`, `Medium` or 1-3), `reset_filter=1`.

## Settings

| Variable | Default | Meaning |
|---|---|---|
| `MQTT_HOST`, `MQTT_PORT` | `mosquitto`, `1883` | the MQTT broker the bridge uses |
| `MQTT_USER`, `MQTT_PASSWORD` | | login of the broker |
| `MQTT_TOPIC_PREFIX` | `ambientika` | topic prefix of the bridge |
| `MQTT_PUBLIC_HOST` | | address of the broker written into the openHAB files, if openHAB reaches it under another one |
| `DISCOVERY_PREFIX` | `homeassistant` | where the room names are read from |
| `HTTP_PORT` | `8099` | port of the start page |
| `HTTP_USER`, `HTTP_PASSWORD` | | protects the gateway with a login (in compose: `GATEWAY_USER`, `GATEWAY_PASSWORD`). The Loxone templates then carry it in their address. |
| `PUBLIC_URL` | | address written into the templates, if it differs from the one in the browser (in compose: `GATEWAY_PUBLIC_URL`) |
| `KNX_ENABLED` | `false` | switches the KNX interface on |
| `KNX_GATEWAY_IP`, `KNX_GATEWAY_PORT` | , `3671` | KNX IP interface or router |
| `KNX_CONNECTION` | | `tunneling`, `tunneling_tcp`, `routing` or `automatic`; empty = tunnel if an address is given, otherwise automatic |
| `KNX_ROUTE_BACK` | `false` | `true` when the gateway is behind NAT (Docker network) |
| `KNX_LOCAL_IP`, `KNX_INDIVIDUAL_ADDRESS` | | own network address and KNX address, for routing |
| `KNX_MAIN_GROUP`, `KNX_FIRST_MIDDLE_GROUP` | `5`, `0` | where the address blocks start. A middle group holds 12 units, a main group from middle group 0 on 96; further units stay reachable over Loxone, openHAB and HTTP |
| `KNX_STATE_FILE` | `/data/knx_units.json` | keeps the block of every unit |
| `KNX_RESEND_MINUTES` | `60` | how often all status values are sent again; 0 = only on change |
| `KNX_RATE_LIMIT` | `10` | telegrams per second sent to the bus at most; 0 = no limit |
| `KNX_MULTICAST_GROUP` | `224.0.23.12` | multicast address for KNXnet/IP routing |
| `LOG_LEVEL` | `INFO` | `DEBUG` shows every HTTP request |

## With or without the cloud

The Ambientika MQTT Bridge reads and controls the units through the Ambientika cloud and therefore needs internet.
For power users who want to be independent of our servers there is the
[Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app): in its local mode
(`HA_DISCOVERY_PROFILE=addon`) the units talk directly to your home server, entirely without the cloud. The gateway
works with it unchanged; point `MQTT_HOST` to the broker of the Local App. In local mode a coupled Slave is
commanded through its Master's entry.

## Security

The gateway has no encryption and is meant for your home network. Do not make port 8099 reachable from the
internet. `HTTP_USER` and `HTTP_PASSWORD` protect it against other devices in your network.

## How it is tested

- Against the real bridge with a stand-in for the Ambientika cloud: values, every input of the Loxone template
  against the real answer, every output of the template carried out, Slave commands, errors, all 12 languages.
- Against the local bridge of the Ambientika Local App with a simulated unit, without any cloud.
- openHAB: the generated files in a real openHAB 5.0.1 - things online, values, commands, filter reset, sitemap.
- KNX: against a second KNX stack over KNXnet/IP routing - status values, commands, read requests, restart.
- Stress test with a real broker: room names with special characters in all templates and 12 languages, broken
  MQTT messages, invalid commands, login, a broker that fails and comes back, 110 units, many requests at once.

Not tested yet: the import of the templates in Loxone Config and a real Miniserver, the import of the address file
in the ETS, and a real KNX installation. The templates follow the format the LoxBerry project generates for Loxone
Config. Please report your experience as an [issue](https://github.com/ambientika-eu/ambientika-mqtt-bridge/issues)
or to info@ambientika.eu.

## Versions

- 1.0.1 - More robust: room names with line breaks or a backslash no longer break the openHAB files, a broken
  value (NaN) in one message no longer blocks the pages, more than 96 units no longer produce invalid KNX group
  addresses, many requests at the same moment are answered without waiting.
- 1.0.0 - First version: Loxone templates, openHAB files, KNX, HTTP.

## Licence

MIT – [LICENSE](../LICENSE)

*NeuraCell-X® is a registered trademark of Südwind / Ambientika. Patent pending. Loxone, openHAB and KNX are
trademarks of their owners; this gateway is not a product of theirs.*
