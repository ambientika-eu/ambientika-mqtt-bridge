#!/usr/bin/env python3
"""Ambientika Gateway - ready-made connections for Loxone, openHAB and KNX.

The gateway reads the topics of the Ambientika MQTT Bridge (or of the local
bridge of the Ambientika Local App with HA_DISCOVERY_PROFILE=addon) and offers

  * an HTTP interface made for the Loxone Miniserver, with the templates for
    Loxone Config (Virtual HTTP Inputs and Virtual Outputs) generated for
    every unit,
  * the files for openHAB (things, items, sitemap), generated for the units
    found,
  * a KNX interface (optional, see knx_link.py): every unit as group addresses.

Start page: http://<host>:8099/
"""
import base64
import hmac
import json
import logging
import math
import os
import re
import signal
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlsplit
from xml.sax.saxutils import quoteattr

import paho.mqtt.client as mqtt

VERSION = "1.0.1"
log = logging.getLogger("gateway")

MODES = ["Smart", "Auto", "ManualHeatRecovery", "Night", "AwayHome", "Surveillance",
         "TimedExpulsion", "Expulsion", "Intake", "MasterSlaveFlow", "SlaveMasterFlow", "Off"]
FAN = ["Low", "Medium", "High"]                       # 1..3
HUMIDITY_LEVEL = ["Dry", "Normal", "Moist"]           # 0..2
LIGHT = ["NotAvailable", "Off", "Low", "Medium"]      # 0..3
AIR = ["Bad", "Poor", "Medium", "Good", "VeryGood"]   # 0..4
FILTER = ["Good", "Medium", "Bad"]                    # 0..2
# The modes offered as single push buttons in the Loxone template and in KNX scenes
BUTTON_MODES = ["Smart", "Auto", "Night", "AwayHome", "Surveillance", "TimedExpulsion", "Off"]
LANGS = ["en", "de", "it", "fr", "es", "nl", "pl", "pt", "sv", "da", "cs", "sl"]
SERIAL_RE = re.compile(r"^[A-Za-z0-9_-]{4,40}$")
NOT_UNITS = {"bridge", "neuracell", "radon", "dewpoint", "weather"}

_HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(_HERE, "i18n.json"), encoding="utf-8") as _f:
    I18N = json.load(_f)


def env(name, default=""):
    v = os.environ.get(name)
    return default if v is None or v == "" else v


def truthy(v):
    return str(v).strip().lower() in ("1", "true", "yes", "on", "press")


def number(v):
    """v when it is a real, finite number (no bool, no NaN, no Infinity), otherwise None."""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return v if math.isfinite(v) else None


def clean_json(data):
    """JSON as received, with NaN and Infinity (which json.loads accepts) replaced by None."""
    if isinstance(data, float):
        return data if math.isfinite(data) else None
    if isinstance(data, dict):
        return {k: clean_json(v) for k, v in data.items()}
    if isinstance(data, list):
        return [clean_json(v) for v in data]
    return data


def clean_name(text):
    """A room name on one line: control characters and line breaks become single spaces."""
    return " ".join(re.sub(r"[\x00-\x1f\x7f]", " ", text).split())


def index_of(names, value):
    """Position of a name in a list, case-insensitive; None when unknown."""
    if not isinstance(value, str):
        return None
    low = value.strip().lower()
    for i, n in enumerate(names):
        if n.lower() == low:
            return i
    return None


def as_number(v):
    """A number sent by Loxone or KNX ('3', '3.0', '3,0'); None when it is not one."""
    try:
        f = float(str(v).strip().replace(",", "."))
    except (TypeError, ValueError):
        return None
    return int(round(f)) if f == f and abs(f) < 1e6 else None


def name_or_number(names, value, offset=0):
    """Accepts 'Night' as well as '3' and returns the name; None when neither fits."""
    i = index_of(names, value)
    if i is not None:
        return names[i]
    n = as_number(value)
    if n is not None and 0 <= n - offset < len(names):
        return names[n - offset]
    return None


class Unit:
    def __init__(self, serial):
        self.serial = serial
        self.name = None
        self.state = {}
        self.online = None          # True / False / None = not reported yet
        self.zone_master = None     # serial of the zone Master, for a coupled Slave
        self.seen = 0.0

    @property
    def label(self):
        return self.name or ("Ambientika " + self.serial[-4:])

    @property
    def role(self):
        return str(self.state.get("device_role") or "")

    @property
    def is_master(self):
        r = self.role.lower()
        return r == "master" or r == ""

    def numbers(self):
        """All values of the unit as numbers, the form Loxone and KNX work with."""
        s = self.state

        def num(key, names, offset=0):
            v = number(s.get(key + "_num"))
            if v is not None:
                return int(v)
            i = index_of(names, s.get(key))
            return None if i is None else i + offset

        def val(key):
            return number(s.get(key))

        temp, hum = val("temperature"), val("humidity")
        t_avg, h_avg = val("temperature_avg"), val("humidity_avg")
        mode = num("operating_mode", MODES)
        filt = number(s.get("filter_status_num"))
        if filt is None:
            filt = index_of(FILTER, s.get("filters_status"))
        return {
            "online": 1 if self.online else 0,
            "master": 1 if self.is_master else 0,
            "temp": temp,
            "temp_avg": t_avg if t_avg is not None else temp,
            "humidity": hum,
            "humidity_avg": h_avg if h_avg is not None else hum,
            "air_quality": num("air_quality", AIR),
            "operating_mode": mode,
            "running": None if mode is None else (0 if mode == MODES.index("Off") else 1),
            "fan_speed": num("fan_speed", FAN, 1),
            "humidity_level": num("humidity_level", HUMIDITY_LEVEL),
            "light_sensor_level": num("light_sensor_level", LIGHT),
            "filter": None if filt is None else int(filt),
            "humidity_alarm": 1 if s.get("humidity_alarm") in (True, "True", "true", 1) else 0,
            "night": 1 if s.get("night_alarm") in (True, "True", "true", 1) else 0,
        }


class Gateway:
    i18n = I18N

    def __init__(self):
        self.prefix = env("MQTT_TOPIC_PREFIX", "ambientika").strip("/")
        self.discovery = env("DISCOVERY_PREFIX", "homeassistant").strip("/")
        self.mqtt_host = env("MQTT_HOST", "mosquitto")
        self.mqtt_port = int(env("MQTT_PORT", "1883"))
        self.http_port = int(env("HTTP_PORT", "8099"))
        self.http_user = env("HTTP_USER")
        self.http_password = env("HTTP_PASSWORD")
        self.public_url = env("PUBLIC_URL").rstrip("/")
        self.lock = threading.RLock()
        self.units = {}
        self.names = {}
        self.neuracell = {}
        self.bridge_online = None
        self.connected = False
        self.stopping = False
        self.listeners = []         # called with (unit) after every change, e.g. by KNX
        self.knx = None
        try:
            self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="ambientika-gateway-%d" % os.getpid())
        except AttributeError:      # paho-mqtt 1.x
            self.client = mqtt.Client(client_id="ambientika-gateway-%d" % os.getpid())
        if env("MQTT_USER"):
            self.client.username_pw_set(env("MQTT_USER"), env("MQTT_PASSWORD") or None)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    # ----- MQTT -----------------------------------------------------------
    def start_mqtt(self):
        self.client.reconnect_delay_set(1, 30)
        self.client.connect_async(self.mqtt_host, self.mqtt_port, keepalive=60)
        self.client.loop_start()

    def _on_connect(self, client, userdata, flags, rc, *rest):
        code = getattr(rc, "value", rc)
        if code != 0:
            log.error("MQTT broker %s:%s refused the connection (%s). Check MQTT_USER and MQTT_PASSWORD.",
                      self.mqtt_host, self.mqtt_port, rc)
            return
        self.connected = True
        log.info("Connected to the MQTT broker %s:%s", self.mqtt_host, self.mqtt_port)
        p = self.prefix
        # names and zone Masters first, so a unit is complete when its state arrives
        for t in ("%s/button/+/config" % self.discovery, "%s/+/reset_info" % p, "%s/+/availability" % p,
                  "%s/+/state" % p, "%s/neuracell/addon_state" % p):
            client.subscribe(t)

    def _on_disconnect(self, client, userdata, *rest):
        if self.connected and not self.stopping:
            log.warning("Connection to the MQTT broker lost, reconnecting")
        self.connected = False

    def unit(self, serial):
        u = self.units.get(serial)
        if u is None:
            u = self.units[serial] = Unit(serial)
            u.name = self.names.get(serial)
            log.info("Unit found: %s", serial)
        return u

    def _on_message(self, client, userdata, msg):
        try:
            self._handle(msg.topic, msg.payload.decode("utf-8", "replace"))
        except Exception:                                   # never let one message stop the loop
            log.exception("Message on %s could not be read", msg.topic)

    def _handle(self, topic, text):
        if topic.startswith(self.discovery + "/"):
            try:
                data = json.loads(text)
            except ValueError:
                return
            dev = data.get("device") if isinstance(data, dict) else None
            if not isinstance(dev, dict):
                return
            ids = dev.get("identifiers")
            serial = ids[0] if isinstance(ids, list) and ids else None
            name = dev.get("name")
            name = clean_name(name) if isinstance(name, str) else ""
            if isinstance(serial, str) and name:
                with self.lock:
                    self.names[serial] = name
                    if serial in self.units:
                        self.units[serial].name = name
            return
        parts = topic[len(self.prefix) + 1:].split("/")
        if len(parts) != 2:
            return
        serial, what = parts
        changed = None
        with self.lock:
            if serial == "bridge":
                if what == "availability":
                    self.bridge_online = text.strip().lower() == "online"
                return
            if serial == "neuracell":
                if what in ("state", "addon_state"):
                    try:
                        data = clean_json(json.loads(text))
                    except ValueError:
                        return
                    if isinstance(data, dict):
                        self.neuracell = data
                        changed = "neuracell"
                else:
                    return
            elif serial in NOT_UNITS or not SERIAL_RE.match(serial):
                return
            elif what == "state":
                try:
                    data = clean_json(json.loads(text))
                except ValueError:
                    return
                if not isinstance(data, dict) or "operating_mode" not in data:
                    return
                u = self.unit(serial)
                u.state = data
                u.seen = time.time()
                if u.online is None:
                    u.online = True
                changed = u
            elif what == "availability":
                u = self.unit(serial)
                u.online = text.strip().lower() == "online"
                changed = u
            elif what == "reset_info":
                try:
                    data = json.loads(text)
                except ValueError:
                    return
                m = re.search(r"\(([A-Za-z0-9_-]{4,40})\)\s*$", str((data if isinstance(data, dict) else {}).get("zone_master") or ""))
                self.unit(serial).zone_master = m.group(1) if m else None
        if changed is not None:
            for fn in list(self.listeners):
                try:
                    fn(changed)
                except Exception:
                    log.exception("Listener failed")

    def neuracell_numbers(self):
        n = self.neuracell

        def flag(*keys):
            for k in keys:
                if k in n:
                    return 1 if n[k] in (True, "True", "true", "ON", "on", 1) else 0
            return 0

        radon = n.get("radon", n.get("radonValue"))
        return {
            "radon_protection": flag("radon_protection", "radonProtectionActive"),
            "dewpoint_block": flag("dewpoint_block", "ventilationBlockedDewpoint"),
            "radon": number(radon),
        }

    # ----- Commands ---------------------------------------------------------
    def target(self, serial):
        """A coupled Slave runs with its zone Master, so its commands go to the Master."""
        u = self.units.get(serial)
        if u is not None and not u.is_master and u.zone_master and u.zone_master in self.units:
            return u.zone_master
        return serial

    def publish(self, serial, attribute, value):
        topic = "%s/%s/set/%s" % (self.prefix, serial, attribute)
        log.info("Command: %s = %s", topic, value)
        self.client.publish(topic, value, qos=1)

    def command(self, serial, params):
        """Carries out a command given as {key: value}; returns (done, errors)."""
        done, errors = [], []
        if serial not in self.units:
            return done, ["unknown unit " + serial]
        if not self.connected:
            return done, ["no connection to the MQTT broker"]
        tgt = self.target(serial)
        for key, raw in params.items():
            key = key.lower()
            if key == "operating_mode":
                v = name_or_number(MODES, raw)
                if v is None:
                    errors.append("operating_mode: %s" % raw)
                    continue
                self.publish(tgt, "operating_mode", v)
                done.append("operating_mode=" + v)
            elif key == "fan_speed":
                v = name_or_number(FAN, raw, 1)
                if v is None:
                    errors.append("fan_speed: %s" % raw)
                    continue
                self.publish(tgt, "fan_speed", v)
                done.append("fan_speed=" + v)
            elif key == "manual":
                # 0 = Off, 1..3 = heat recovery with this fan speed (in Smart and
                # Auto the unit chooses the fan speed itself)
                n = as_number(raw)
                if n is None or not 0 <= n <= 3:
                    errors.append("manual: %s" % raw)
                    continue
                if n == 0:
                    self.publish(tgt, "operating_mode", "Off")
                    done.append("operating_mode=Off")
                else:
                    self.publish(tgt, "operating_mode", "ManualHeatRecovery")
                    self.publish(tgt, "fan_speed", FAN[n - 1])
                    done.append("operating_mode=ManualHeatRecovery,fan_speed=" + FAN[n - 1])
            elif key == "running":
                # 0 = Off, 1 = back to the last operating mode (Smart when none is known)
                n = as_number(raw)
                if n is None or n not in (0, 1):
                    errors.append("running: %s" % raw)
                    continue
                if n == 0:
                    mode = "Off"
                else:
                    last = (self.units[tgt].state if tgt in self.units else {}).get("last_operating_mode")
                    mode = last if index_of(MODES, last) is not None and last != "Off" else "Smart"
                self.publish(tgt, "operating_mode", mode)
                done.append("operating_mode=" + mode)
            elif key == "humidity_level":
                v = name_or_number(HUMIDITY_LEVEL, raw)
                if v is None:
                    errors.append("humidity_level: %s" % raw)
                    continue
                self.publish(tgt, "humidity_level", v)
                done.append("humidity_level=" + v)
            elif key == "light_sensor_level":
                v = name_or_number(LIGHT, raw)
                if v is None or v == "NotAvailable":
                    errors.append("light_sensor_level: %s" % raw)
                    continue
                self.publish(tgt, "light_sensor_level", v)
                done.append("light_sensor_level=" + v)
            elif key == "reset_filter":
                if truthy(raw):
                    self.publish(serial, "reset_filter", "PRESS")
                    done.append("reset_filter")
            else:
                errors.append("unknown key " + key)
        return done, errors

    # ----- Loxone -----------------------------------------------------------
    @staticmethod
    def lox_lines(values):
        out = []
        for k, v in values.items():
            if v is None:
                continue
            out.append("%s=%s" % (k, ("%.1f" % v) if isinstance(v, float) else v))
        return "\r\n".join(out) + "\r\n"

    def lox_inputs(self, lang):
        t = I18N[lang]
        return [
            ("online", "Online", False), ("master", "Master", False),
            ("temp", t["temp"], True), ("temp_avg", "%s (%s)" % (t["temp"], t["mean"]), True),
            ("humidity", t["hum"], True), ("humidity_avg", "%s (%s)" % (t["hum"], t["mean"]), True),
            ("air_quality", "%s (0-4)" % t["air"], True),
            ("operating_mode", "%s (0-11)" % t["mode"], True),
            ("fan_speed", "%s (1-3)" % t["fan"], True),
            ("humidity_level", "%s (0-2)" % t["humlvl"], True),
            ("light_sensor_level", "%s (0-3)" % t["light"], True),
            ("filter", "%s (0-2)" % t["filter"], True),
            ("humidity_alarm", t["hum_alarm"], False), ("night", t["night"], False),
        ]

    def lox_vi(self, base, unit, lang):
        rows = ['<?xml version="1.0" encoding="utf-8"?>',
                "<VirtualInHttp Title=%s Comment=%s Address=%s PollingTime=\"30\">" % (
                    quoteattr("Ambientika " + unit.label), quoteattr("Ambientika Gateway %s, %s" % (VERSION, unit.serial)),
                    quoteattr("%s/loxone/%s/state" % (base, unit.serial)))]
        for key, title, analog in self.lox_inputs(lang):
            rows.append("\t<VirtualInHttpCmd Title=%s Comment=\"\" Check=%s Signed=\"true\" Analog=\"%s\" "
                        "SourceValLow=\"0\" DestValLow=\"0\" SourceValHigh=\"100\" DestValHigh=\"100\" "
                        "DefVal=\"0\" MinVal=\"-2147483647\" MaxVal=\"2147483647\"/>" % (
                            quoteattr(title), quoteattr("\\i%s=\\i\\v" % key), "true" if analog else "false"))
        rows.append("</VirtualInHttp>")
        return "\r\n".join(rows) + "\r\n"

    def lox_vi_neuracell(self, base, lang):
        t = I18N[lang]
        rows = ['<?xml version="1.0" encoding="utf-8"?>',
                "<VirtualInHttp Title=\"Ambientika NeuraCell-X\" Comment=%s Address=%s PollingTime=\"30\">" % (
                    quoteattr("Ambientika Gateway %s" % VERSION), quoteattr(base + "/loxone/neuracell/state"))]
        for key, title, analog in (("radon_protection", t["radon_prot"], False), ("dewpoint_block", t["dew_block"], False),
                                   ("radon", "Radon (Bq/m3)", True)):
            rows.append("\t<VirtualInHttpCmd Title=%s Comment=\"\" Check=%s Signed=\"true\" Analog=\"%s\" "
                        "SourceValLow=\"0\" DestValLow=\"0\" SourceValHigh=\"100\" DestValHigh=\"100\" "
                        "DefVal=\"0\" MinVal=\"-2147483647\" MaxVal=\"2147483647\"/>" % (
                            quoteattr(title), quoteattr("\\i%s=\\i\\v" % key), "true" if analog else "false"))
        rows.append("</VirtualInHttp>")
        return "\r\n".join(rows) + "\r\n"

    def lox_vo(self, base, unit, lang):
        t = I18N[lang]
        path = "/loxone/%s/set?" % unit.serial
        cmds = [("%s (0-11)" % t["mode"], path + "operating_mode=<v>", True),
                ("%s (1-3)" % t["fan"], path + "fan_speed=<v>", True),
                ("%s (0-3)" % t["manual"], path + "manual=<v>", True),
                ("%s (0-2)" % t["humlvl"], path + "humidity_level=<v>", True),
                ("%s (1-3)" % t["light"], path + "light_sensor_level=<v>", True)]
        cmds += [("%s: %s" % (t["mode"], m), path + "operating_mode=" + m, False) for m in BUTTON_MODES]
        cmds.append((t["freset"], path + "reset_filter=1", False))
        rows = ['<?xml version="1.0" encoding="utf-8"?>',
                "<VirtualOut Title=%s Comment=%s Address=%s CmdInit=\"\" CloseAfterSend=\"true\" CmdSep=\"\" >" % (
                    quoteattr("Ambientika " + unit.label), quoteattr("Ambientika Gateway %s, %s" % (VERSION, unit.serial)),
                    quoteattr(base))]
        for i, (title, cmd, analog) in enumerate(cmds, 1):
            rows.append("\t<VirtualOutCmd ID=\"%d\" Title=%s Comment=\"\" CmdOnMethod=\"GET\" CmdOn=%s CmdOnHTTP=\"\" "
                        "CmdOnPost=\"\" CmdOffMethod=\"GET\" CmdOff=\"\" CmdOffHTTP=\"\" CmdOffPost=\"\" "
                        "Analog=\"%s\" Repeat=\"0\" RepeatRate=\"0\"/>" % (
                            i, quoteattr(title), quoteattr(cmd), "true" if analog else "false"))
        rows.append("</VirtualOut>")
        return "\r\n".join(rows) + "\r\n"

    # ----- openHAB ----------------------------------------------------------
    @staticmethod
    def oh_id(text):
        s = re.sub(r"[^A-Za-z0-9]+", "_", text.encode("ascii", "ignore").decode() or "Unit").strip("_")
        return s or "Unit"

    @staticmethod
    def oh_text(text):
        """A text inside the double quotes of an openHAB file."""
        return str(text).replace("\\", "/").replace('"', "'")

    def oh_units(self):
        """(unit, item prefix) with item names that stay unique."""
        used, out = set(), []
        for u in self.sorted_units():
            base = "Ambientika_" + self.oh_id(u.label)
            name = base if base not in used else base + "_" + u.serial[-4:]
            used.add(name)
            out.append((u, name))
        return out

    def oh_things(self, broker_host, lang):
        t = I18N[lang]
        p = self.prefix
        rows = ["// Ambientika Gateway %s - openHAB things, generated %s" % (VERSION, time.strftime("%Y-%m-%d %H:%M")),
                "// Needs the MQTT binding and the JSONPath transformation.",
                'Bridge mqtt:broker:ambientika "Ambientika MQTT" [ host="%s", port=%d, secure=false%s ] {' % (
                    self.oh_text(broker_host), self.mqtt_port,
                    (', username="%s", password="%s"' % (self.oh_text(env("MQTT_USER")), "CHANGE_ME")) if env("MQTT_USER") else "")]
        for u, _ in self.oh_units():
            s = "%s/%s" % (p, u.serial)
            st = 'stateTopic="%s/state", transformationPattern="JSONPATH:$.%%s"' % s
            rows += [
                '    Thing topic %s "Ambientika %s" [ availabilityTopic="%s/availability", payloadAvailable="online", payloadNotAvailable="offline" ] {' % (
                    u.serial, self.oh_text(u.label), s),
                "    Channels:",
                '        Type string : operating_mode "%s" [ %s, commandTopic="%s/set/operating_mode", allowedStates="%s" ]' % (
                    t["mode"], st % "operating_mode", s, ",".join(MODES)),
                '        Type string : fan_speed "%s" [ %s, commandTopic="%s/set/fan_speed", allowedStates="%s" ]' % (
                    t["fan"], st % "fan_speed", s, ",".join(FAN)),
                '        Type string : humidity_level "%s" [ %s, commandTopic="%s/set/humidity_level", allowedStates="%s" ]' % (
                    t["humlvl"], st % "humidity_level", s, ",".join(HUMIDITY_LEVEL)),
                '        Type string : light_sensor_level "%s" [ %s, commandTopic="%s/set/light_sensor_level", allowedStates="%s" ]' % (
                    t["light"], st % "light_sensor_level", s, ",".join(LIGHT[1:])),
                '        Type number : temperature "%s" [ %s, unit="°C" ]' % (t["temp"], st % "temperature"),
                '        Type number : humidity "%s" [ %s ]' % (t["hum"], st % "humidity"),
                '        Type string : air_quality "%s" [ %s ]' % (t["air"], st % "air_quality"),
                '        Type string : filters_status "%s" [ %s ]' % (t["filter"], st % "filters_status"),
                '        Type switch : humidity_alarm "%s" [ %s, on="true", off="false" ]' % (t["hum_alarm"], st % "humidity_alarm"),
                '        Type switch : night_alarm "%s" [ %s, on="true", off="false" ]' % (t["night"], st % "night_alarm"),
                '        Type string : reset_filter "%s" [ commandTopic="%s/set/reset_filter" ]' % (t["freset"], s),
                "    }"]
        rows.append("}")
        return "\n".join(rows) + "\n"

    def oh_items(self, lang):
        t = I18N[lang]
        rows = ["// Ambientika Gateway %s - openHAB items" % VERSION, "Group gAmbientika \"Ambientika\" <fan>", ""]
        for u, n in self.oh_units():
            ch = '{ channel="mqtt:topic:ambientika:%s:%%s" }' % u.serial
            lab = self.oh_text(u.label)
            rows += [
                'String %s_Mode "%s %s [%%s]" <fan> (gAmbientika) %s' % (n, lab, t["mode"], ch % "operating_mode"),
                'String %s_Fan "%s %s [%%s]" <fan> (gAmbientika) %s' % (n, lab, t["fan"], ch % "fan_speed"),
                'String %s_HumidityLevel "%s %s [%%s]" <humidity> (gAmbientika) %s' % (n, lab, t["humlvl"], ch % "humidity_level"),
                'String %s_LightSensor "%s %s [%%s]" <light> (gAmbientika) %s' % (n, lab, t["light"], ch % "light_sensor_level"),
                'Number:Temperature %s_Temperature "%s %s [%%.1f %%unit%%]" <temperature> (gAmbientika) %s' % (n, lab, t["temp"], ch % "temperature"),
                'Number %s_Humidity "%s %s [%%.0f %%%%]" <humidity> (gAmbientika) %s' % (n, lab, t["hum"], ch % "humidity"),
                'String %s_AirQuality "%s %s [%%s]" <smoke> (gAmbientika) %s' % (n, lab, t["air"], ch % "air_quality"),
                'String %s_Filter "%s %s [%%s]" <error> (gAmbientika) %s' % (n, lab, t["filter"], ch % "filters_status"),
                'Switch %s_HumidityAlarm "%s %s" <alarm> (gAmbientika) %s' % (n, lab, t["hum_alarm"], ch % "humidity_alarm"),
                'Switch %s_Night "%s %s" <moon> (gAmbientika) %s' % (n, lab, t["night"], ch % "night_alarm"),
                'String %s_FilterReset "%s %s" <settings> (gAmbientika) %s' % (n, lab, t["freset"], ch % "reset_filter"),
                ""]
        return "\n".join(rows)

    def oh_sitemap(self, lang):
        t = I18N[lang]
        rows = ["// Ambientika Gateway %s - openHAB sitemap" % VERSION, 'sitemap ambientika label="Ambientika" {']
        for u, n in self.oh_units():
            rows += [
                '    Frame label="%s" {' % self.oh_text(u.label),
                "        Selection item=%s_Mode mappings=[%s]" % (n, ", ".join('%s="%s"' % (m, m) for m in MODES)),
                '        Switch item=%s_Fan mappings=[Low="1", Medium="2", High="3"]' % n,
                "        Text item=%s_Temperature" % n,
                "        Text item=%s_Humidity" % n,
                "        Text item=%s_AirQuality" % n,
                "        Text item=%s_Filter" % n,
                '        Switch item=%s_HumidityLevel mappings=[Dry="Dry", Normal="Normal", Moist="Moist"]' % n,
                '        Switch item=%s_LightSensor mappings=[Off="Off", Low="Low", Medium="Medium"]' % n,
                "        Text item=%s_HumidityAlarm" % n,
                '        Switch item=%s_FilterReset mappings=[PRESS="%s"]' % (n, t["freset"]),
                "    }"]
        rows.append("}")
        return "\n".join(rows) + "\n"

    # ----- Views --------------------------------------------------------------
    def sorted_units(self):
        with self.lock:
            return sorted(self.units.values(), key=lambda u: (u.label.lower(), u.serial))

    def api_units(self):
        out = []
        for u in self.sorted_units():
            out.append({"serial": u.serial, "name": u.label, "role": u.role or None, "online": bool(u.online),
                        "zone_master": u.zone_master, "values": u.numbers(), "state": u.state})
        return out

    def page(self, base, lang):
        t = I18N[lang]
        e = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        q = "?lang=" + lang
        units = self.sorted_units()
        h = ["<!doctype html><html lang=\"%s\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">" % lang,
             "<title>Ambientika Gateway</title><style>",
             "body{font:16px/1.5 system-ui,Segoe UI,Arial,sans-serif;margin:0;background:#f4f5f6;color:#2c2f33}",
             "main{max-width:980px;margin:0 auto;padding:24px 16px 48px}h1{font-size:26px;margin:0 0 4px}h2{font-size:20px;margin:32px 0 8px}",
             "table{border-collapse:collapse;width:100%;background:#fff}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #e3e5e8;vertical-align:top}",
             "th{font-size:13px;color:#5d6065;font-weight:600}a.b{display:inline-block;padding:4px 10px;margin:2px 4px 2px 0;border:1px solid #2c2f33;border-radius:4px;color:#2c2f33;text-decoration:none;font-size:14px}",
             "a.b:hover{background:#2c2f33;color:#fff}.w{background:#fff3cd;padding:10px 12px;border-radius:4px}.l a{margin-right:6px;font-size:13px;color:#5d6065}",
             ".ok{color:#1a7f37}.no{color:#b42318}code{background:#eceef0;padding:1px 4px;border-radius:3px}small{color:#5d6065}",
             "</style></head><body><main>",
             "<p class=\"l\">" + " ".join("<a href=\"/?lang=%s\">%s</a>" % (x, x.upper()) if x != lang else "<b>%s</b>" % x.upper() for x in LANGS) + "</p>",
             "<h1>Ambientika Gateway</h1><p>%s <small>Version %s</small></p>" % (e(t["intro"]), VERSION)]
        if not self.connected:
            h.append("<p class=\"w\">%s (%s:%s)</p>" % (e(t["broker_down"]), e(self.mqtt_host), self.mqtt_port))
        h.append("<h2>%s</h2>" % e(t["units"]))
        if not units:
            h.append("<p class=\"w\">%s</p>" % e(t["none"]))
        else:
            h.append("<table><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th>%s</th></tr>" % tuple(
                e(x) for x in (t["room"], t["serial"], t["role"], t["status"], t["mode"], t["temp"] + " / " + t["hum"])))
            for u in units:
                n = u.numbers()
                h.append("<tr><td>%s</td><td><code>%s</code></td><td>%s</td><td class=\"%s\">%s</td><td>%s</td><td>%s</td></tr>" % (
                    e(u.label), e(u.serial), e(u.role or "-"), "ok" if u.online else "no",
                    e(t["online"] if u.online else t["offline"]), e(u.state.get("operating_mode", "-")),
                    e("%s °C / %s %%" % (n["temp"] if n["temp"] is not None else "-", n["humidity"] if n["humidity"] is not None else "-"))))
            h.append("</table>")
        h.append("<h2>Loxone</h2><p>%s</p>" % e(t["lox_p"]))
        if units:
            h.append("<table>")
            for u in units:
                h.append("<tr><td>%s</td><td><a class=\"b\" href=\"/loxone/%s/VI.xml%s\">%s</a><a class=\"b\" href=\"/loxone/%s/VO.xml%s\">%s</a></td></tr>" % (
                    e(u.label), quote(u.serial), q, e(t["vi"]), quote(u.serial), q, e(t["vo"])))
            h.append("<tr><td>NeuraCell-X&reg;</td><td><a class=\"b\" href=\"/loxone/neuracell/VI.xml%s\">%s</a></td></tr></table>" % (q, e(t["vi"])))
        h.append("<h2>openHAB</h2><p>%s</p>" % e(t["oh_p"]))
        if units:
            h.append("<p>" + "".join("<a class=\"b\" href=\"/openhab/ambientika.%s%s\">ambientika.%s</a>" % (x, q, x) for x in ("things", "items", "sitemap")) + "</p>")
        h.append("<h2>KNX</h2>")
        if self.knx is None:
            h.append("<p>%s</p>" % e(t["knx_off"]))
        else:
            h.append("<p class=\"%s\">%s</p>" % (("ok", e(t["knx_conn"])) if self.knx.connected else ("no", e(t["knx_noconn"]))))
            rows = self.knx.table(lang)
            if rows:
                h.append("<p>%s <a class=\"b\" href=\"/knx/ambientika-ets.csv%s\">%s</a></p><table><tr><th>%s</th><th>%s</th><th>%s</th><th>%s</th><th></th></tr>" % (
                    e(t["knx_on"]), q, e(t["knx_csv"]), e(t["room"]), e(t["function"]), e(t["address"]), e(t["dpt"])))
                for room, func, ga, dpt, direction in rows:
                    h.append("<tr><td>%s</td><td>%s</td><td><code>%s</code></td><td>%s</td><td>%s</td></tr>" % (
                        e(room), e(func), e(ga), e(dpt), e(t["write"] if direction == "w" else t["read"])))
                h.append("</table>")
        h.append("<h2>HTTP</h2><p>%s <a href=\"/api/units\"><code>%s/api/units</code></a></p>" % (e(t["api_p"]), e(base)))
        h.append("</main></body></html>")
        return "".join(h)


class Handler(BaseHTTPRequestHandler):
    server_version = "AmbientikaGateway/" + VERSION
    gw = None

    def log_message(self, fmt, *args):
        log.debug("HTTP %s " + fmt, self.address_string(), *args)

    def send(self, code, body, ctype="text/plain; charset=utf-8", filename=None):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        if filename:
            ascii_name = filename.encode("ascii", "ignore").decode() or "ambientika"
            self.send_header("Content-Disposition", "attachment; filename=\"%s\"; filename*=UTF-8''%s" % (ascii_name, quote(filename)))
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def authorised(self):
        gw = self.gw
        if not gw.http_user and not gw.http_password:
            return True
        head = self.headers.get("Authorization", "")
        if head.startswith("Basic "):
            try:
                user, _, pw = base64.b64decode(head[6:]).decode("utf-8").partition(":")
            except Exception:
                user = pw = ""
            if hmac.compare_digest(user.encode("utf-8"), gw.http_user.encode("utf-8")) and \
                    hmac.compare_digest(pw.encode("utf-8"), gw.http_password.encode("utf-8")):
                return True
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Ambientika Gateway"')
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def base_url(self, with_login=False):
        """Address of this gateway as the caller reached it. with_login adds user and
        password, the only way the Loxone Miniserver can send them."""
        gw = self.gw
        if gw.public_url:
            base = gw.public_url
        else:
            host = self.headers.get("Host") or ("localhost:%d" % gw.http_port)
            if not re.match(r"^[A-Za-z0-9.\-\[\]:]+$", host):
                host = "localhost:%d" % gw.http_port
            base = "http://" + host
        if with_login and (gw.http_user or gw.http_password) and "@" not in base:
            scheme, _, rest = base.partition("://")
            base = "%s://%s:%s@%s" % (scheme, quote(gw.http_user, safe=""), quote(gw.http_password, safe=""), rest)
        return base

    def language(self, query):
        want = (query.get("lang") or [""])[0].lower()
        if want in I18N:
            return want
        for part in (self.headers.get("Accept-Language") or "").split(","):
            code = part.split(";")[0].strip().lower()[:2]
            if code in I18N:
                return code
        return "en"

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        gw = self.gw
        try:
            url = urlsplit(self.path)
            query = parse_qs(url.query, keep_blank_values=True)
            path = [p for p in url.path.split("/") if p]
            if path == ["health"]:
                return self.send(200 if gw.connected else 503, "ok\n" if gw.connected else "no connection to the MQTT broker\n")
            if not self.authorised():
                return
            lang = self.language(query)
            base = self.base_url()
            if not path:
                return self.send(200, gw.page(base, lang), "text/html; charset=utf-8")
            if path[0] == "api" and path[1:2] == ["units"]:
                if len(path) == 2:
                    return self.send(200, json.dumps({"units": gw.api_units(), "neuracell": gw.neuracell_numbers(),
                                                      "bridge_online": gw.bridge_online, "version": VERSION},
                                                     ensure_ascii=False, indent=1), "application/json; charset=utf-8")
                one = [u for u in gw.api_units() if u["serial"] == path[2]]
                if not one:
                    return self.send(404, "unknown unit\n")
                if len(path) == 4 and path[3] == "set":
                    done, errors = gw.command(path[2], {k: v[-1] for k, v in query.items() if k != "lang"})
                    return self.send(200 if done and not errors else 400,
                                     json.dumps({"done": done, "errors": errors}), "application/json; charset=utf-8")
                return self.send(200, json.dumps(one[0], ensure_ascii=False, indent=1), "application/json; charset=utf-8")
            if path[0] == "loxone" and len(path) == 3:
                serial, what = path[1], path[2]
                base = self.base_url(with_login=True)
                if serial == "neuracell":
                    if what == "state":
                        return self.send(200, gw.lox_lines(gw.neuracell_numbers()))
                    if what == "VI.xml":
                        return self.send(200, gw.lox_vi_neuracell(base, lang), "application/xml; charset=utf-8",
                                         "VI_Ambientika_NeuraCell-X.xml")
                    return self.send(404, "not found\n")
                with gw.lock:
                    unit = gw.units.get(serial)
                if unit is None:
                    return self.send(404, "unknown unit\n")
                if what == "state":
                    return self.send(200, gw.lox_lines(unit.numbers()))
                if what == "set":
                    done, errors = gw.command(serial, {k: v[-1] for k, v in query.items() if k != "lang"})
                    if errors or not done:
                        return self.send(400, "ERROR " + "; ".join(errors or ["nothing to do"]) + "\n")
                    return self.send(200, "OK " + ", ".join(done) + "\n")
                safe = re.sub(r"[^A-Za-z0-9_-]+", "_", unit.label.encode("ascii", "ignore").decode()).strip("_") or unit.serial
                if what == "VI.xml":
                    return self.send(200, gw.lox_vi(base, unit, lang), "application/xml; charset=utf-8", "VI_Ambientika_%s.xml" % safe)
                if what == "VO.xml":
                    return self.send(200, gw.lox_vo(base, unit, lang), "application/xml; charset=utf-8", "VO_Ambientika_%s.xml" % safe)
                return self.send(404, "not found\n")
            if path[0] == "openhab" and len(path) == 2:
                broker = (query.get("broker") or [""])[0] or env("MQTT_PUBLIC_HOST")
                if not re.match(r"^[A-Za-z0-9._\-\[\]:]{1,253}$", broker or ""):      # a host name or an IP address, nothing else
                    broker = ""
                if not broker:
                    # the address openHAB reaches the broker at: its IP address when one is
                    # configured, otherwise the host this page was opened with
                    own = re.match(r"^\d+\.\d+\.\d+\.\d+$", gw.mqtt_host) and not gw.mqtt_host.startswith("127.")
                    broker = gw.mqtt_host if own else urlsplit(base).hostname
                if path[1] == "ambientika.things":
                    return self.send(200, gw.oh_things(broker, lang), filename="ambientika.things")
                if path[1] == "ambientika.items":
                    return self.send(200, gw.oh_items(lang), filename="ambientika.items")
                if path[1] == "ambientika.sitemap":
                    return self.send(200, gw.oh_sitemap(lang), filename="ambientika.sitemap")
            if path[0] == "knx" and path[1:] == ["ambientika-ets.csv"] and gw.knx is not None:
                return self.send(200, gw.knx.ets_csv(lang).encode("utf-8-sig"), "text/csv; charset=utf-8", "ambientika-ets.csv")
            return self.send(404, "not found\n")
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            log.exception("Request %s failed", self.path)
            try:
                self.send(500, "internal error\n")
            except Exception:
                pass


def main():
    logging.basicConfig(level=getattr(logging, env("LOG_LEVEL", "INFO").upper(), logging.INFO),
                        format="%(asctime)s %(levelname)-7s %(message)s", stream=sys.stdout)
    gw = Gateway()
    log.info("Ambientika Gateway %s - MQTT %s:%s, topics %s/#, page on port %s", VERSION, gw.mqtt_host, gw.mqtt_port,
             gw.prefix, gw.http_port)
    if truthy(env("KNX_ENABLED", "false")):
        from knx_link import KnxLink
        try:
            gw.knx = KnxLink(gw)
            gw.knx.start()
        except ValueError as exc:
            log.error("KNX: %s - KNX stays switched off", exc)
            gw.knx = None
    gw.start_mqtt()
    Handler.gw = gw
    # a Miniserver asks for all units at the same moment: room for that many waiting connections
    ThreadingHTTPServer.request_queue_size = 128
    httpd = ThreadingHTTPServer(("0.0.0.0", gw.http_port), Handler)
    httpd.daemon_threads = True

    def stop(*_):
        # "docker stop" sends SIGTERM; as the first process of a container Python
        # would ignore it without a handler. shutdown() must not run in this thread.
        threading.Thread(target=httpd.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        log.info("Stopping")
        gw.stopping = True
        gw.client.disconnect()
        gw.client.loop_stop()
        if gw.knx is not None:
            gw.knx.stop()
        httpd.server_close()


if __name__ == "__main__":
    main()
