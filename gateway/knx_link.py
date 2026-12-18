"""KNX interface of the Ambientika Gateway: every unit as group addresses.

Switched on with KNX_ENABLED=true. The gateway connects to a KNX IP interface
or router (KNXnet/IP tunnelling or routing) and

  * sends the values of every unit to its status group addresses when they
    change, and answers read requests,
  * carries out what is written to the command group addresses.

Addresses: main group KNX_MAIN_GROUP (default 5). Every unit gets a block of
20 addresses: the first unit <main>/<middle>/1-20, the second 21-40, ... twelve
units per middle group. The block of a unit is kept in KNX_STATE_FILE, so the
addresses stay the same after a restart.
"""
import asyncio
import json
import logging
import os
import threading
import time

from xknx import XKNX
from xknx.dpt import DPT2ByteUnsigned, DPTArray, DPTBinary, DPTHumidity, DPTTemperature, DPTValue1Ucount
from xknx.io import ConnectionConfig, ConnectionType
from xknx.telegram import GroupAddress, Telegram
from xknx.telegram.apci import GroupValueRead, GroupValueResponse, GroupValueWrite

log = logging.getLogger("gateway.knx")

BLOCK = 20
UNITS_PER_MIDDLE = 12
# offset, key, data point type, direction (r = status sent by the gateway, w = command), i18n key or text
FUNCTIONS = [
    (1, "running", "1.001", "w", "On / Off"),
    (2, "running", "1.001", "r", "On / Off"),
    (3, "operating_mode", "5.010", "w", "mode"),
    (4, "operating_mode", "5.010", "r", "mode"),
    (5, "fan_speed", "5.010", "w", "fan"),
    (6, "fan_speed", "5.010", "r", "fan"),
    (7, "manual", "5.010", "w", "manual"),
    (8, "temp", "9.001", "r", "temp"),
    (9, "humidity", "9.007", "r", "hum"),
    (10, "air_quality", "5.010", "r", "air"),
    (11, "filter_due", "1.005", "r", "filter"),
    (12, "humidity_alarm", "1.005", "r", "hum_alarm"),
    (13, "online", "1.011", "r", "Online"),
    (14, "reset_filter", "1.017", "w", "freset"),
    (15, "humidity_level", "5.010", "w", "humlvl"),
    (16, "humidity_level", "5.010", "r", "humlvl"),
    (17, "mode:Smart", "1.017", "w", "Smart"),
    (18, "mode:Night", "1.017", "w", "Night"),
    (19, "mode:AwayHome", "1.017", "w", "AwayHome"),
]
RANGES = {"operating_mode": "0-11", "fan_speed": "1-3", "manual": "0-3", "air_quality": "0-4", "humidity_level": "0-2"}
NEURACELL = [(241, "radon_protection", "1.005", "radon_prot"), (242, "dewpoint_block", "1.005", "dew_block"),
             (243, "radon", "7.001", "Radon (Bq/m3)")]


def env(name, default=""):
    v = os.environ.get(name)
    return default if v is None or v == "" else v


def encode(dpt, value):
    """KNX payload of a value, None when the value does not fit the type."""
    try:
        if dpt.startswith("1."):
            return DPTBinary(1 if value else 0)
        if dpt == "5.010":
            return DPTValue1Ucount.to_knx(int(value))
        if dpt == "9.001":
            return DPTTemperature.to_knx(float(value))
        if dpt == "9.007":
            return DPTHumidity.to_knx(float(value))
        if dpt == "7.001":
            return DPT2ByteUnsigned.to_knx(max(0, min(65535, int(round(float(value))))))
    except Exception:
        return None
    return None


class KnxLink:
    def __init__(self, gw):
        self.i18n = gw.i18n
        self.gw = gw
        try:
            self.main = int(env("KNX_MAIN_GROUP", "5"))
            self.first_middle = int(env("KNX_FIRST_MIDDLE_GROUP", "0"))
        except ValueError:
            raise ValueError("KNX_MAIN_GROUP and KNX_FIRST_MIDDLE_GROUP must be numbers") from None
        if not 0 <= self.main <= 31 or not 0 <= self.first_middle <= 7:
            raise ValueError("KNX_MAIN_GROUP must be 0 to 31 and KNX_FIRST_MIDDLE_GROUP 0 to 7")
        # a main group has the middle groups 0 to 7, each holds 12 units
        self.capacity = (8 - self.first_middle) * UNITS_PER_MIDDLE
        self._full = set()          # units that got no block, each reported once
        self.state_file = env("KNX_STATE_FILE", "/data/knx_units.json")
        self.resend_s = max(0.0, float(env("KNX_RESEND_MINUTES", "60"))) * 60
        self.index = {}             # serial -> block number, 0-based
        self.sent = {}              # group address -> last value sent
        self.commands = {}          # group address -> (serial, key)
        self.status = {}            # group address -> (serial or None, key, dpt)
        self.connected = False
        self.loop = None
        self.xknx = None
        self._stop = threading.Event()
        self._warned = False
        self._load()

    # ----- addresses -------------------------------------------------------
    def _load(self):
        try:
            with open(self.state_file, encoding="utf-8") as fh:
                data = json.load(fh)
            self.index = {str(k): int(v) for k, v in data.items()
                          if isinstance(v, int) and not isinstance(v, bool) and 0 <= v < self.capacity}
        except FileNotFoundError:
            pass
        except Exception as exc:
            log.warning("KNX: %s could not be read (%s), the units get new address blocks", self.state_file, exc)

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self.state_file) or ".", exist_ok=True)
            tmp = self.state_file + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.index, fh, indent=1, sort_keys=True)
            os.replace(tmp, self.state_file)
        except Exception as exc:
            if not self._warned:
                self._warned = True
                log.warning("KNX: %s cannot be written (%s). Without it the group addresses of the units can "
                            "change after a restart - mount a volume at /data.", self.state_file, exc)

    def block(self, serial):
        """Number of the unit's address block; None when the main group is full."""
        if serial not in self.index:
            used = set(self.index.values())
            n = 0
            while n in used:
                n += 1
            if n >= self.capacity:
                if serial not in self._full:
                    self._full.add(serial)
                    log.warning("KNX: no group addresses left for unit %s - main group %d holds %d units from middle "
                                "group %d on. It stays reachable over Loxone, openHAB and HTTP.",
                                serial, self.main, self.capacity, self.first_middle)
                return None
            self.index[serial] = n
            self._save()
            self._map(serial)
            log.info("KNX: unit %s uses %s to %s", serial, self.ga(serial, 1), self.ga(serial, BLOCK - 1))
        return self.index[serial]

    def ga(self, serial, offset):
        n = self.index[serial]
        return "%d/%d/%d" % (self.main, self.first_middle + n // UNITS_PER_MIDDLE, (n % UNITS_PER_MIDDLE) * BLOCK + offset)

    def neuracell_ga(self, offset):
        return "%d/%d/%d" % (self.main, self.first_middle, offset)

    def _map(self, serial):
        for offset, key, dpt, direction, _ in FUNCTIONS:
            if direction == "w":
                self.commands[self.ga(serial, offset)] = (serial, key)
            else:
                self.status[self.ga(serial, offset)] = (serial, key, dpt)

    # ----- life cycle -------------------------------------------------------
    def start(self):
        for serial in list(self.index):
            self._map(serial)
        for offset, key, dpt, _ in NEURACELL:
            self.status[self.neuracell_ga(offset)] = (None, key, dpt)
        self._thread = threading.Thread(target=self._run, name="knx", daemon=True)
        self._thread.start()

    def stop(self):
        """Ends the connection properly, so a tunnel of the KNX interface is free again at once."""
        self._stop.set()
        if self.on_change in self.gw.listeners:
            self.gw.listeners.remove(self.on_change)
        thread = getattr(self, "_thread", None)
        if thread is not None:
            thread.join(8)

    def _run(self):
        try:
            asyncio.run(self._main())
        except Exception:
            log.exception("KNX interface stopped")

    def _config(self):
        kind = env("KNX_CONNECTION", "").lower()
        gateway_ip = env("KNX_GATEWAY_IP") or None
        if not kind:
            kind = "tunneling" if gateway_ip else "automatic"
        types = {"automatic": ConnectionType.AUTOMATIC, "routing": ConnectionType.ROUTING,
                 "tunneling": ConnectionType.TUNNELING, "tunneling_tcp": ConnectionType.TUNNELING_TCP}
        if kind not in types:
            raise ValueError("KNX_CONNECTION must be automatic, routing, tunneling or tunneling_tcp")
        return kind, ConnectionConfig(
            connection_type=types[kind], gateway_ip=gateway_ip, gateway_port=int(env("KNX_GATEWAY_PORT", "3671")),
            local_ip=env("KNX_LOCAL_IP") or None, individual_address=env("KNX_INDIVIDUAL_ADDRESS") or None,
            multicast_group=env("KNX_MULTICAST_GROUP", "224.0.23.12"), auto_reconnect=True, auto_reconnect_wait=5,
            # behind NAT (Docker bridge network) the KNX interface must answer to the sender's address
            route_back=env("KNX_ROUTE_BACK", "false").strip().lower() in ("1", "true", "yes", "on"))

    async def _main(self):
        self.loop = asyncio.get_running_loop()
        kind, config = self._config()
        self.xknx = XKNX(telegram_received_cb=self._on_telegram, connection_state_changed_cb=self._on_connection,
                         rate_limit=int(env("KNX_RATE_LIMIT", "10")), connection_config=config,
                         multicast_group=env("KNX_MULTICAST_GROUP", "224.0.23.12"))
        log.info("KNX: connecting (%s%s), main group %d", kind,
                 (" to " + config.gateway_ip) if config.gateway_ip else "", self.main)
        while not self._stop.is_set():
            try:
                await self.xknx.start()
                break
            except Exception as exc:
                log.error("KNX: no connection (%s) - trying again in 30 s", exc)
                for _ in range(30):
                    if self._stop.is_set():
                        return
                    await asyncio.sleep(1)
        self.gw.listeners.append(self.on_change)
        await self._send_all()
        last = time.time()
        while not self._stop.is_set():
            await asyncio.sleep(1)
            if self.resend_s and time.time() - last >= self.resend_s:
                last = time.time()
                self.sent.clear()
                await self._send_all()
        await self.xknx.stop()

    def _on_connection(self, state):
        name = getattr(state, "name", str(state))
        now = name == "CONNECTED"
        if now != self.connected:
            log.info("KNX: %s", "connected to the bus" if now else "connection to the bus lost")
        self.connected = now
        if now:
            self.sent.clear()
            self._submit(self._send_all())

    # ----- gateway -> KNX ---------------------------------------------------
    def values(self, serial):
        """Values of a unit by key; None = not known."""
        with self.gw.lock:
            unit = self.gw.units.get(serial)
            if unit is None:
                return {}
            n = unit.numbers()
        n["filter_due"] = None if n.get("filter") is None else (1 if n["filter"] >= 2 else 0)
        return n

    def on_change(self, changed):
        """Called by the gateway (MQTT thread) after every change."""
        serial = None if changed == "neuracell" else changed.serial
        self._submit(self._send(serial))

    def _submit(self, coro):
        """Hands work to the KNX thread; dropped while the interface is not running."""
        loop = self.loop
        if loop is None or self._stop.is_set() or loop.is_closed():
            coro.close()
            return
        try:
            asyncio.run_coroutine_threadsafe(coro, loop)
        except RuntimeError:            # the loop was closed in this very moment
            coro.close()

    async def _send_all(self):
        with self.gw.lock:
            serials = list(self.gw.units)
        for serial in serials:
            await self._send(serial)
        await self._send(None)

    async def _send(self, serial):
        if self.xknx is None:
            return
        if serial is None:
            vals = self.gw.neuracell_numbers()
            pairs = [(self.neuracell_ga(offset), vals.get(key), dpt) for offset, key, dpt, _ in NEURACELL]
        else:
            if self.block(serial) is None:
                return
            vals = self.values(serial)
            pairs = [(self.ga(serial, offset), vals.get(key), dpt)
                     for offset, key, dpt, direction, _ in FUNCTIONS if direction == "r"]
        for ga, value, dpt in pairs:
            if value is None or self.sent.get(ga) == value:
                continue
            payload = encode(dpt, value)
            if payload is None:
                continue
            self.sent[ga] = value
            await self.xknx.telegrams.put(Telegram(destination_address=GroupAddress(ga), payload=GroupValueWrite(payload)))

    # ----- KNX -> gateway ---------------------------------------------------
    def _on_telegram(self, telegram):
        try:
            ga = str(telegram.destination_address)
            payload = telegram.payload
            if isinstance(payload, GroupValueRead):
                target = self.status.get(ga)
                if target is None:
                    return
                serial, key, dpt = target
                value = (self.gw.neuracell_numbers() if serial is None else self.values(serial)).get(key)
                data = None if value is None else encode(dpt, value)
                if data is not None:
                    self._submit(self.xknx.telegrams.put(
                        Telegram(destination_address=GroupAddress(ga), payload=GroupValueResponse(data))))
                return
            if not isinstance(payload, GroupValueWrite):
                return
            target = self.commands.get(ga)
            if target is None:
                return
            serial, key = target
            raw = payload.value
            number = (raw.value & 1) if isinstance(raw, DPTBinary) else (raw.value[0] if isinstance(raw, DPTArray) and raw.value else None)
            if number is None:
                return
            if key.startswith("mode:"):
                params = {"operating_mode": key[5:]} if number else {}
            elif key == "reset_filter":
                params = {"reset_filter": "1"} if number else {}
            else:
                params = {key: str(number)}
            if not params:
                return
            done, errors = self.gw.command(serial, params)
            if errors:
                log.warning("KNX: %s on %s not carried out: %s", params, ga, "; ".join(errors))
            else:
                log.info("KNX: %s -> %s", ga, ", ".join(done))
        except Exception:
            log.exception("KNX telegram could not be handled")

    # ----- views --------------------------------------------------------------
    def _title(self, text, key, lang):
        t = self.i18n[lang]
        label = t.get(text, text)
        return "%s (%s)" % (label, RANGES[key]) if key in RANGES else label

    def table(self, lang):
        """(room, function, group address, data point type, direction) for the page and the ETS file."""
        t = self.i18n[lang]
        rows = []
        for u in self.gw.sorted_units():
            if self.block(u.serial) is None:
                continue
            for offset, key, dpt, direction, text in FUNCTIONS:
                title = self._title(text, key.split(":")[0], lang)
                if key.startswith("mode:"):
                    title = "%s: %s" % (t["mode"], text)
                rows.append((u.label, title, self.ga(u.serial, offset), dpt, direction))
        for offset, key, dpt, text in NEURACELL:
            rows.append(("NeuraCell-X", t.get(text, text), self.neuracell_ga(offset), dpt, "r"))
        return rows

    def ets_csv(self, lang):
        """Group addresses for the ETS import: CSV, format 1/1 (name, address), separator semicolon."""
        t = self.i18n[lang]
        q = lambda s: '"%s"' % str(s).replace('"', "'")
        out = [";".join(q(x) for x in ("Group name", "Address", "Central", "Unfiltered", "Description", "DatapointType", "Security")),
               ";".join((q("Ambientika"), q("%d/-/-" % self.main), q(""), q(""), q(""), q(""), q("Auto")))]
        middles = set()
        for room, title, ga, dpt, direction in self.table(lang):
            middle = ga.rsplit("/", 1)[0]
            if middle not in middles:
                middles.add(middle)
                out.append(";".join((q("Ambientika %s" % middle.split("/")[1]), q(middle + "/-"), q(""), q(""), q(""), q(""), q("Auto"))))
            major, minor = dpt.split(".")
            out.append(";".join((q("%s %s%s" % (room, title, "" if direction == "w" else " - " + t["status"])), q(ga), q(""), q(""),
                                 q(t["write"] if direction == "w" else t["read"]), q("DPST-%d-%d" % (int(major), int(minor))), q("Auto"))))
        return "\r\n".join(out) + "\r\n"
