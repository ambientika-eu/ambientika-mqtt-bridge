#!/usr/bin/env python3
"""System test of the Ambientika Gateway.

The gateway runs as a real process next to the real bridge (bridge.py), a real
Mosquitto and the stand-in for the Ambientika cloud (sim/fake_cloud.py) - the
rig of test_system_sim.py. Checked from outside, the way a Loxone Miniserver,
openHAB or a KNX device sees it:

  python gateway/test_gateway_system.py          HTTP: Loxone, openHAB files, JSON
  python gateway/test_gateway_system.py --knx    additionally the KNX interface, against
                                                 a second KNX stack over KNXnet/IP routing

Needs mosquitto on the PATH (or its path in SIM_MOSQUITTO), like test_system_sim.py.
"""
import csv
import io
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import xml.dom.minidom

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GATEWAY = os.path.join(ROOT, "gateway", "ambientika_gateway.py")
WITH_KNX = "--knx" in sys.argv[1:]
LANGS = ["en", "de", "it", "fr", "es", "nl", "pl", "pt", "sv", "da", "cs", "sl"]


def load_rig():
    """Broker, cloud stand-in, MQTT listener and bridge process of the bridge's system test."""
    path = os.path.join(ROOT, "test_system_sim.py")
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    end = src.index("\ndef ", src.index("class Bridge:"))      # the classes, not its scenarios
    ns = {"__name__": "rig", "__file__": path}
    argv, sys.argv = sys.argv, [path]
    try:
        exec(compile(src[:end], path, "exec"), ns)
    finally:
        sys.argv = argv
    return ns


RIG = load_rig()
wait, MASTER, SLAVE = RIG["wait"], RIG["MASTER"], RIG["SLAVE"]
passed, failed = [], []


def check(name, ok, detail=""):
    (passed if ok else failed).append(name)
    print(("  ok    " if ok else "  FAIL  ") + name + ("" if ok else "   " + str(detail)[:500]), flush=True)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class GatewayProcess:
    def __init__(self, broker, **extra):
        self.port = free_port()
        self.logfile = tempfile.NamedTemporaryFile("w+", suffix=".log", delete=False)
        env = dict(os.environ, MQTT_HOST="127.0.0.1", MQTT_PORT=str(broker.port), HTTP_PORT=str(self.port), **extra)
        self.proc = subprocess.Popen([sys.executable, GATEWAY], env=env, stdout=self.logfile, stderr=subprocess.STDOUT)
        self.base = "http://127.0.0.1:%d" % self.port

    def get(self, path, headers=None):
        try:
            r = urllib.request.urlopen(urllib.request.Request(self.base + path, headers=headers or {}), timeout=10)
            return r.status, r.read().decode("utf-8-sig"), dict(r.headers)
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8"), dict(e.headers)
        except OSError as e:
            return 0, str(e), {}

    def log(self):
        self.logfile.flush()
        with open(self.logfile.name, encoding="utf-8") as fh:
            return fh.read()

    def stop(self):
        self.proc.terminate()
        try:
            self.proc.wait(15)
        except subprocess.TimeoutExpired:
            self.proc.kill()
        return self.proc.returncode


def errors_in(log):
    """The first error of a log with the lines that follow it; empty when there is none."""
    rows = log.splitlines()
    for i, row in enumerate(rows):
        if "ERROR" in row or "Traceback" in row:
            return " | ".join(rows[i:i + 12])
    return ""


def lines(text):
    return dict(line.split("=", 1) for line in text.split("\r\n") if line)


def complete(get):
    """Number of units the gateway knows with their values (a unit is listed as soon as
    the bridge reports it online; its values follow with the next state message)."""
    try:
        return len([u for u in json.loads(get("/api/units")[1])["units"] if u["values"]["operating_mode"] is not None])
    except (ValueError, KeyError):
        return 0


def http_part(broker, cloud, spy, bridge):
    print("\nLoxone, openHAB, JSON")
    gw = GatewayProcess(broker)
    get = gw.get

    def master():
        return json.loads(spy.last("ambientika/%s/state" % MASTER))

    try:
        check("starts and connects to the broker", wait(lambda: get("/health")[0] == 200, 20), get("/health"))
        check("finds all 5 units with their values", wait(lambda: complete(get) == 5, 40), get("/api/units")[1][:300])
        wait(lambda: {u["serial"]: u for u in json.loads(get("/api/units")[1])["units"]}[SLAVE]["zone_master"], 15)
        units = {u["serial"]: u for u in json.loads(get("/api/units")[1])["units"]}
        check("room name from the bridge", units[MASTER]["name"] == "Flur", units[MASTER]["name"])
        check("a Slave knows its Master", units[SLAVE]["zone_master"] == MASTER and units[MASTER]["zone_master"] is None)

        status, text, _ = get("/loxone/%s/state" % MASTER)
        kv = lines(text)
        want = {"temp": "21", "humidity": "55", "operating_mode": "0", "fan_speed": "2", "online": "1", "master": "1",
                "filter": "0", "air_quality": "3"}
        check("Loxone state of the Master", status == 200 and all(kv.get(k) == v for k, v in want.items()), text)
        check("Loxone state of a Slave says master=0", lines(get("/loxone/%s/state" % SLAVE)[1]).get("master") == "0")

        # Templates: well-formed, address filled in, every recognition finds its value in the real answer
        status, vi, head = get("/loxone/%s/VI.xml?lang=de" % MASTER, {"Host": "192.168.1.50:8099"})
        root = xml.dom.minidom.parseString(vi.encode("utf-8")).documentElement
        check("inputs template: address, title, polling",
              root.tagName == "VirtualInHttp" and root.getAttribute("Address") == "http://192.168.1.50:8099/loxone/%s/state" % MASTER
              and root.getAttribute("Title") == "Ambientika Flur" and root.getAttribute("PollingTime") == "30", vi[:300])
        check("inputs template: file name", "VI_Ambientika_Flur.xml" in head.get("Content-Disposition", ""), head)
        cmds, hit, titles = root.getElementsByTagName("VirtualInHttpCmd"), True, set()
        for node in cmds:
            key = re.fullmatch(r"\\i(.+)\\i\\v", node.getAttribute("Check")).group(1)
            pos = text.find(key)        # Loxone reads the number behind the FIRST occurrence of the text
            number = re.match(r"-?\d+(?:\.\d+)?", text[pos + len(key):]) if pos >= 0 else None
            if not number or kv.get(key[:-1]) != number.group(0):
                hit = False
                print("        recognition", key, "finds", number and number.group(0), "instead of", kv.get(key[:-1]))
            titles.add(node.getAttribute("Title"))
        check("inputs template: every recognition finds its value", hit and len(cmds) == 14, len(cmds))
        check("inputs template: German titles", {"Temperatur", "Luftfeuchtigkeit", "Betriebsart (0-11)", "Lüfterstufe (1-3)"} <= titles, titles)
        check("inputs template: CRLF line ends", vi.count("\r\n") == len(cmds) + 3 and "\n" not in vi.replace("\r\n", ""))

        status, vo, _ = get("/loxone/%s/VO.xml?lang=de" % MASTER, {"Host": "192.168.1.50:8099"})
        out = xml.dom.minidom.parseString(vo.encode("utf-8")).documentElement
        outputs = out.getElementsByTagName("VirtualOutCmd")
        check("outputs template: address and 13 commands",
              out.tagName == "VirtualOut" and out.getAttribute("Address") == "http://192.168.1.50:8099" and len(outputs) == 13, vo[:300])

        def run(title, value=None):
            """Carries out an output of the template the way the Miniserver does."""
            node = [n for n in outputs if n.getAttribute("Title") == title][0]
            assert (node.getAttribute("Analog") == "true") == (value is not None), title
            cmd = node.getAttribute("CmdOn")
            return get(cmd.replace("<v>", str(value)) if value is not None else cmd)

        def becomes(**want):
            return wait(lambda: all(master().get(k) == v for k, v in want.items()), 30)

        check("output operating mode 3 -> Night", run("Betriebsart (0-11)", 3)[0] == 200 and becomes(operating_mode="Night"))
        check("output manual 3 -> heat recovery, High", run("Manuell (0-3)", 3)[0] == 200
              and becomes(operating_mode="ManualHeatRecovery", fan_speed="High"), master())
        check("output fan speed 1 -> Low", run("Lüfterstufe (1-3)", 1)[0] == 200 and becomes(fan_speed="Low"))
        check("output humidity level 0 -> Dry", run("Feuchteschwelle (0-2)", 0)[0] == 200 and becomes(humidity_level="Dry"))
        check("output light sensor 3 -> Medium", run("Dämmerungssensor (1-3)", 3)[0] == 200 and becomes(light_sensor_level="Medium"))
        check("output manual 0 -> Off", run("Manuell (0-3)", 0)[0] == 200 and becomes(operating_mode="Off"))
        for mode in ("Smart", "Auto", "Night", "AwayHome", "Surveillance", "TimedExpulsion", "Off"):
            check("push button " + mode, run("Betriebsart: " + mode)[0] == 200 and becomes(operating_mode=mode), master()["operating_mode"])
        run("Betriebsart: Smart")
        becomes(operating_mode="Smart")

        cloud.unit(MASTER, set={"humidityAlarm": True, "filtersStatus": "Bad", "airQuality": "VeryGood"})
        check("filter due, humidity alarm, air quality reach Loxone",
              wait(lambda: all(x in get("/loxone/%s/state" % MASTER)[1] for x in ("filter=2", "humidity_alarm=1", "air_quality=4")), 60),
              get("/loxone/%s/state" % MASTER)[1])
        cloud.clear()
        check("output filter reset reaches the cloud", run("Filter-Reset")[0] == 200 and wait(lambda: cloud.log("reset-filter"), 30))

        check("a command to a Slave switches its Master",
              get("/loxone/%s/set?operating_mode=Night" % SLAVE)[0] == 200 and becomes(operating_mode="Night"))
        check("the state for Loxone follows", wait(lambda: "operating_mode=3" in get("/loxone/%s/state" % MASTER)[1], 20))
        check("values that do not exist -> 400", all(get("/loxone/%s/set?%s" % (MASTER, q))[0] == 400
                                                     for q in ("operating_mode=Boost", "fan_speed=7", "manual=9", "nothing=1")))
        check("unknown unit -> 404", get("/loxone/FFFFFFFFFFFF/state")[0] == 404 and get("/loxone/FFFFFFFFFFFF/set?operating_mode=Off")[0] == 404)
        check("JSON command", get("/api/units/%s/set?operating_mode=Smart&fan_speed=3" % MASTER)[0] == 200 and becomes(operating_mode="Smart"))

        status, text, _ = get("/loxone/neuracell/state")
        check("NeuraCell-X state", status == 200 and "radon_protection=0" in text and "dewpoint_block=0" in text, text)
        check("NeuraCell-X template", xml.dom.minidom.parseString(get("/loxone/neuracell/VI.xml")[1].encode("utf-8"))
              .documentElement.getAttribute("Address").endswith("/loxone/neuracell/state"))

        good = True
        for lang in LANGS:
            status, page, _ = get("/?lang=" + lang)
            if status != 200 or "Flur" not in page or "/loxone/%s/VI.xml?lang=%s" % (MASTER, lang) not in page or "ambientika.things" not in page:
                good = False
                print("        page", lang, status)
            for kind in ("VI", "VO"):
                xml.dom.minidom.parseString(get("/loxone/%s/%s.xml?lang=%s" % (MASTER, kind, lang))[1].encode("utf-8"))
        check("start page and templates in 12 languages", good)
        check("language of the browser", "Ihre Geräte" in get("/", {"Accept-Language": "de-DE,de;q=0.9"})[1]
              and "Your units" in get("/", {"Accept-Language": "xx"})[1])

        things = get("/openhab/ambientika.things?lang=de", {"Host": "192.168.1.50:8099"})[1]
        items, sitemap = get("/openhab/ambientika.items?lang=de")[1], get("/openhab/ambientika.sitemap?lang=de")[1]
        check("openHAB things", things.count("Thing topic ") == 5 and 'host="192.168.1.50"' in things
              and 'stateTopic="ambientika/%s/state"' % MASTER in things and things.count("{") == things.count("}"), things[:300])
        check("openHAB items belong to the things", items.count("channel=") == 55
              and all("mqtt:topic:ambientika:%s:operating_mode" % s in items for s in units))
        check("openHAB sitemap", sitemap.count("Frame label=") == 5 and sitemap.count("{") == sitemap.count("}"))
        check("the bridge rejected nothing", not [l for l in bridge.log().splitlines() if "Invalid value" in l or "Unsupported attribute" in l])
    finally:
        code = gw.stop()
        log = gw.log()
        check("stops on SIGTERM", code == 0 and "Stopping" in log, code)
        check("gateway log without errors", not errors_in(log), errors_in(log))

    print("\nLogin")
    gw = GatewayProcess(broker, HTTP_USER="haus", HTTP_PASSWORD="ge heim/1")
    try:
        wait(lambda: gw.get("/health")[0] == 200, 20)
        wait(lambda: complete(lambda path: gw.get(path, {"Authorization": "Basic aGF1czpnZSBoZWltLzE="})) == 5, 40)
        check("without login -> 401", gw.get("/")[0] == 401 and gw.get("/loxone/%s/state" % MASTER)[0] == 401)
        check("wrong password -> 401", gw.get("/", {"Authorization": "Basic aGF1czpmYWxzY2g="})[0] == 401)
        vi = gw.get("/loxone/%s/VI.xml" % MASTER, {"Authorization": "Basic aGF1czpnZSBoZWltLzE=", "Host": "192.168.1.50:8099"})[1]
        check("the template carries the login", 'Address="http://haus:ge%%20heim%%2F1@192.168.1.50:8099/loxone/%s/state"' % MASTER in vi, vi[:300])
    finally:
        gw.stop()


def knx_part(broker, cloud, spy, bridge):
    print("\nKNX")
    import asyncio
    import threading
    from xknx import XKNX
    from xknx.dpt import DPTArray, DPTBinary, DPTHumidity, DPTTemperature
    from xknx.io import ConnectionConfig, ConnectionType
    from xknx.telegram import GroupAddress, Telegram
    from xknx.telegram.apci import GroupValueRead, GroupValueWrite

    ip = os.environ.get("KNX_TEST_IP") or subprocess.run(["hostname", "-I"], capture_output=True, text=True).stdout.split()[0]
    group = "224.0.23.77"          # a multicast group of its own, away from a real installation
    state_file = tempfile.mktemp(suffix=".json")
    settings = dict(KNX_ENABLED="true", KNX_CONNECTION="routing", KNX_LOCAL_IP=ip, KNX_INDIVIDUAL_ADDRESS="1.1.250",
                    KNX_MULTICAST_GROUP=group, KNX_STATE_FILE=state_file, KNX_RATE_LIMIT="0")
    seen = []                      # (group address, kind of telegram, value)
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()

    def received(telegram):
        value = getattr(telegram.payload, "value", None)
        seen.append((str(telegram.destination_address), type(telegram.payload).__name__, value.value if value is not None else None))

    async def second_device():
        x = XKNX(telegram_received_cb=received, multicast_group=group, connection_config=ConnectionConfig(
            connection_type=ConnectionType.ROUTING, local_ip=ip, individual_address="1.1.251", multicast_group=group))
        await x.start()
        return x

    bus = asyncio.run_coroutine_threadsafe(second_device(), loop).result(20)

    def send(address, payload):
        asyncio.run_coroutine_threadsafe(bus.telegrams.put(Telegram(destination_address=GroupAddress(address), payload=payload)), loop).result(5)

    def last(address, kind="GroupValueWrite"):
        return ([v for a, k, v in seen if a == address and k == kind] or [None])[-1]

    def master():
        return json.loads(spy.last("ambientika/%s/state" % MASTER))

    def table(gw):
        return list(csv.reader(io.StringIO(gw.get("/knx/ambientika-ets.csv?lang=de")[1]), delimiter=";"))

    gw = GatewayProcess(broker, **settings)
    try:
        assert wait(lambda: complete(gw.get) == 5 and len(table(gw)) >= 2 + 1 + 5 * 19 + 3
                    and any(r[0] == "Flur Temperatur - Status" for r in table(gw)), 60), gw.log()[-600:]
        rows = table(gw)
        ga = {r[0]: r[1] for r in rows[2:]}
        dpt = {r[1]: r[5] for r in rows[2:]}
        page = gw.get("/?lang=de")[1]
        check("the page lists the group addresses", ga["Flur Temperatur - Status"] in page and "Mit dem KNX-Bus verbunden" in page)
        check("file for the ETS: head and main group", rows[0][:2] == ["Group name", "Address"] and rows[1][1] == "5/-/-", rows[:2])
        check("file for the ETS: 5 units with 19 addresses each, and NeuraCell-X",
              len([r for r in rows if re.fullmatch(r"\d+/\d+/\d+", r[1])]) == 5 * 19 + 3
              and any(r[1] == "5/0/243" and r[5] == "DPST-7-1" for r in rows), len(rows))
        check("every address once", len({r[1] for r in rows}) == len(rows))
        check("data point types", (dpt[ga["Flur Temperatur - Status"]], dpt[ga["Flur Luftfeuchtigkeit - Status"]],
                                   dpt[ga["Flur Betriebsart (0-11)"]], dpt[ga["Flur On / Off"]]) == ("DPST-9-1", "DPST-9-7", "DPST-5-10", "DPST-1-1"))
        T, H, MODE, FAN, ONLINE, RUN = (ga["Flur %s - Status" % n] for n in (
            "Temperatur", "Luftfeuchtigkeit", "Betriebsart (0-11)", "Lüfterstufe (1-3)", "Online", "On / Off"))
        check("status values arrive on the bus", wait(lambda: all(last(a) is not None for a in (T, H, MODE, FAN, ONLINE, RUN)), 40), seen[:5])
        check("temperature 21 °C as 9.001", abs(DPTTemperature.from_knx(DPTArray(last(T))) - 21) < 0.1, last(T))
        check("humidity 55 % as 9.007", abs(DPTHumidity.from_knx(DPTArray(last(H))) - 55) < 0.1, last(H))
        check("mode 0, fan speed 2, online, running", (last(MODE), last(FAN), last(ONLINE), last(RUN)) == ((0,), (2,), 1, 1))

        def write(name, payload, room="Flur", **want):
            send(ga["%s %s" % (room, name)], GroupValueWrite(payload))
            return wait(lambda: all(master().get(k) == v for k, v in want.items()), 40)

        check("write mode 3 -> Night", write("Betriebsart (0-11)", DPTArray((3,)), operating_mode="Night"), master()["operating_mode"])
        check("status mode 3 on the bus", wait(lambda: last(MODE) == (3,), 40), last(MODE))
        check("write manual 3 -> heat recovery, High", write("Manuell (0-3)", DPTArray((3,)), operating_mode="ManualHeatRecovery", fan_speed="High"))
        check("status fan speed 3 on the bus", wait(lambda: last(FAN) == (3,), 40), last(FAN))
        check("write fan speed 1 -> Low", write("Lüfterstufe (1-3)", DPTArray((1,)), fan_speed="Low"))
        check("write humidity level 2 -> Moist", write("Feuchteschwelle (0-2)", DPTArray((2,)), humidity_level="Moist"))
        check("write off", write("On / Off", DPTBinary(0), operating_mode="Off"))
        check("status running 0 on the bus", wait(lambda: last(RUN) == 0, 40), last(RUN))
        check("write on -> the last operating mode", write("On / Off", DPTBinary(1), operating_mode="ManualHeatRecovery"), master()["operating_mode"])
        for mode in ("Smart", "Night", "AwayHome"):
            check("trigger " + mode, write("Betriebsart: " + mode, DPTBinary(1), operating_mode=mode))
        send(ga["Flur Betriebsart: Smart"], GroupValueWrite(DPTBinary(0)))
        time.sleep(3)
        check("a trigger with 0 does nothing", master()["operating_mode"] == "AwayHome", master()["operating_mode"])
        send(ga["Flur Betriebsart (0-11)"], GroupValueWrite(DPTArray((99,))))
        check("mode 99 is refused, the gateway keeps running",
              wait(lambda: "not carried out" in gw.log(), 10) and gw.proc.poll() is None and master()["operating_mode"] == "AwayHome")

        slave_room = {u["serial"]: u["name"] for u in json.loads(gw.get("/api/units")[1])["units"]}[SLAVE]
        check("a write to a Slave switches its Master", write("Betriebsart (0-11)", DPTArray((0,)), room=slave_room, operating_mode="Smart"))

        cloud.unit(MASTER, set={"humidityAlarm": True, "filtersStatus": "Bad", "airQuality": "VeryGood"})
        due = (ga["Flur Filter - Status"], ga["Flur Feuchtealarm - Status"], ga["Flur Luftqualität (0-4) - Status"])
        check("filter due, humidity alarm, air quality 4 on the bus", wait(lambda: tuple(last(a) for a in due) == (1, 1, (4,)), 80),
              tuple(last(a) for a in due))
        cloud.clear()
        send(ga["Flur Filter-Reset"], GroupValueWrite(DPTBinary(1)))
        check("filter reset reaches the cloud", wait(lambda: cloud.log("reset-filter"), 30))
        count = len(seen)
        send(T, GroupValueRead())
        check("a read request is answered", wait(lambda: any(a == T and k == "GroupValueResponse" for a, k, _ in seen[count:]), 15), seen[count:][:4])

        check("stops on SIGTERM", gw.stop() == 0, gw.proc.returncode)
        first_log = gw.log()
        gw = GatewayProcess(broker, **settings)
        wait(lambda: complete(gw.get) == 5 and len(table(gw)) == len(rows), 60)
        check("the addresses stay after a restart", {r[0]: r[1] for r in table(gw)[2:]} == ga)
        check("gateway log without errors", not errors_in(first_log + gw.log()), errors_in(first_log + gw.log()))
        check("the bridge rejected nothing", not [l for l in bridge.log().splitlines() if "Invalid value" in l or "Unsupported attribute" in l])
    finally:
        gw.stop()
        try:
            asyncio.run_coroutine_threadsafe(bus.stop(), loop).result(10)
        except Exception:
            pass
        if os.path.exists(state_file):
            os.remove(state_file)


def main():
    broker, cloud = RIG["Broker"](), RIG["Cloud"]()
    spy = RIG["Spy"](broker.port)
    bridge = RIG["Bridge"](cloud, broker)
    try:
        assert wait(lambda: spy.last("ambientika/%s/state" % SLAVE) and spy.last("ambientika/%s/reset_info" % MASTER), 60), "the bridge did not start"
        http_part(broker, cloud, spy, bridge)
        if WITH_KNX:
            cloud.unit(MASTER, set={"humidityAlarm": False, "filtersStatus": "Good", "airQuality": "Good", "operatingMode": "Smart",
                                    "fanSpeed": "Medium", "humidityLevel": "Normal"})
            wait(lambda: json.loads(spy.last("ambientika/%s/state" % MASTER)).get("filters_status") == "Good"
                 and json.loads(spy.last("ambientika/%s/state" % MASTER)).get("fan_speed") == "Medium", 60)
            knx_part(broker, cloud, spy, bridge)
    finally:
        for part in (bridge, cloud, spy, broker):
            try:
                part.stop()
            except Exception:
                pass
    print("\n%d passed, %d failed%s" % (len(passed), len(failed), (": " + "; ".join(failed)) if failed else ""))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
