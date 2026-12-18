"""Unit tests of the Ambientika Gateway. Run: python -m unittest -v (in this folder).

They need no broker: the MQTT client is replaced by a recorder. The gateway was
also run against the real bridge with a stand-in for the cloud, against the
local bridge of the Ambientika Local App, in a real openHAB and against a
second KNX stack - see README.md, "How it is tested".
"""
import json
import re
import unittest
import xml.dom.minidom

import ambientika_gateway as g

MASTER, SLAVE = "A0B1C2D3E402", "A0B1C2D3E401"
STATE = {"operating_mode": "Smart", "fan_speed": "Medium", "humidity_level": "Normal", "light_sensor_level": "Low",
         "temperature": 21.5, "humidity": 55, "temperature_avg": None, "humidity_avg": None, "air_quality": "Good",
         "humidity_alarm": False, "filters_status": "Good", "night_alarm": False, "device_role": "Master",
         "last_operating_mode": "Night"}


class Recorder:
    def __init__(self):
        self.sent = []

    def publish(self, topic, payload, qos=0):
        self.sent.append((topic, payload))


def gateway():
    gw = g.Gateway()
    gw.client = Recorder()
    gw.connected = True
    p = gw.prefix
    gw._handle("homeassistant/button/%s_reset_filter/config" % MASTER, json.dumps({"device": {"identifiers": [MASTER], "name": "Flur & Küche"}}))
    gw._handle("%s/%s/state" % (p, MASTER), json.dumps(STATE))
    gw._handle("%s/%s/state" % (p, SLAVE), json.dumps(dict(STATE, device_role="SlaveEqualMaster")))
    gw._handle("%s/%s/reset_info" % (p, SLAVE), json.dumps({"zone_master": "Flur (%s)" % MASTER}))
    gw._handle("%s/%s/availability" % (p, MASTER), "online")
    gw._handle("%s/neuracell/state" % p, json.dumps({"radon_protection": True, "dewpoint_block": False, "radon": 320}))
    return gw


class Values(unittest.TestCase):
    def test_numbers(self):
        n = gateway().units[MASTER].numbers()
        self.assertEqual((n["temp"], n["temp_avg"], n["humidity"], n["operating_mode"], n["fan_speed"], n["humidity_level"],
                          n["light_sensor_level"], n["air_quality"], n["filter"], n["online"], n["master"], n["running"]),
                         (21.5, 21.5, 55, 0, 2, 1, 2, 3, 0, 1, 1, 1))

    def test_numbers_of_the_bridge_win(self):
        gw = gateway()
        gw._handle("ambientika/%s/state" % MASTER, json.dumps(dict(STATE, operating_mode_num=11, operating_mode="Off", fan_speed_num=3)))
        n = gw.units[MASTER].numbers()
        self.assertEqual((n["operating_mode"], n["running"], n["fan_speed"]), (11, 0, 3))

    def test_name_role_and_zone_master(self):
        gw = gateway()
        self.assertEqual(gw.units[MASTER].label, "Flur & Küche")
        self.assertEqual(gw.units[SLAVE].label, "Ambientika E401")
        self.assertEqual(gw.target(SLAVE), MASTER)
        self.assertEqual(gw.target(MASTER), MASTER)

    def test_other_topics_are_no_units(self):
        gw = gateway()
        for topic in ("ambientika/bridge/state", "ambientika/radon/state", "ambientika/x/y/z", "ambientika/ab/state"):
            gw._handle(topic, json.dumps(STATE))
        self.assertEqual(sorted(gw.units), [SLAVE, MASTER])

    def test_neuracell_both_spellings(self):
        gw = gateway()
        self.assertEqual(gw.neuracell_numbers(), {"radon_protection": 1, "dewpoint_block": 0, "radon": 320})
        gw._handle("ambientika/neuracell/state", json.dumps({"radonProtectionActive": False, "ventilationBlockedDewpoint": True}))
        self.assertEqual(gw.neuracell_numbers()["dewpoint_block"], 1)


class Robustness(unittest.TestCase):
    def test_nan_and_infinity_never_reach_a_value(self):
        gw = gateway()
        gw._handle("ambientika/%s/state" % MASTER,
                   '{"operating_mode":"Smart","temperature":NaN,"humidity":Infinity,"operating_mode_num":NaN,'
                   '"fan_speed_num":-Infinity,"filter_status_num":NaN,"filters_status":"Bad","nested":{"x":[1e999]}}')
        n = gw.units[MASTER].numbers()
        self.assertEqual((n["temp"], n["humidity"], n["operating_mode"], n["fan_speed"], n["filter"]), (None, None, 0, None, 2))
        json.dumps(gw.api_units(), allow_nan=False)             # raises if a NaN was left anywhere
        self.assertNotIn("nan", g.Gateway.lox_lines(n).lower())
        gw._handle("ambientika/neuracell/state", '{"radon": NaN, "radon_protection": true}')
        self.assertEqual(gw.neuracell_numbers(), {"radon_protection": 1, "dewpoint_block": 0, "radon": None})
        gw.page("http://x", "en")

    def test_room_names_stay_on_one_line(self):
        gw = gateway()
        gw._handle("homeassistant/button/x/config", json.dumps({"device": {"identifiers": [MASTER], "name": "  Flur\n\tOG\x00 1 "}}))
        self.assertEqual(gw.units[MASTER].label, "Flur OG 1")
        gw._handle("homeassistant/button/x/config", json.dumps({"device": {"identifiers": [MASTER], "name": "\n \t"}}))
        self.assertEqual(gw.units[MASTER].label, "Flur OG 1")    # an empty name changes nothing
        for junk in ("x", "[]", '"text"', "null", "5", '{"device":5}', '{"device":{"identifiers":"%s","name":"X"}}' % MASTER,
                     '{"device":{"identifiers":[5],"name":"X"}}', '{"device":{"identifiers":["%s"],"name":5}}' % MASTER):
            gw._handle("homeassistant/button/x/config", junk)   # must neither raise nor rename
        self.assertEqual(gw.units[MASTER].label, "Flur OG 1")

    def test_texts_cannot_break_the_openhab_files(self):
        gw = gateway()
        gw._handle("homeassistant/button/x/config", json.dumps({"device": {"identifiers": [MASTER], "name": 'Keller "Nord"\\'}}))
        for text in (gw.oh_things('x", evil="1', "en"), gw.oh_items("en"), gw.oh_sitemap("en")):
            for line in text.split("\n"):
                self.assertEqual(line.count('"') % 2, 0, line)
                self.assertNotIn('\\"', line)
        self.assertIn("Keller 'Nord'/", gw.oh_items("en"))


class Commands(unittest.TestCase):
    def send(self, serial, **params):
        gw = gateway()
        done, errors = gw.command(serial, params)
        return gw.client.sent, done, errors

    def test_mode_by_number_and_name(self):
        for value in ("3", "3.0", "Night", "night"):
            sent, _, errors = self.send(MASTER, operating_mode=value)
            self.assertEqual((sent, errors), ([("ambientika/%s/set/operating_mode" % MASTER, "Night")], []))

    def test_fan_speed(self):
        self.assertEqual(self.send(MASTER, fan_speed="1")[0], [("ambientika/%s/set/fan_speed" % MASTER, "Low")])
        self.assertEqual(self.send(MASTER, fan_speed="High")[0], [("ambientika/%s/set/fan_speed" % MASTER, "High")])

    def test_manual_sets_mode_first(self):
        sent = self.send(MASTER, manual="2")[0]
        self.assertEqual(sent, [("ambientika/%s/set/operating_mode" % MASTER, "ManualHeatRecovery"),
                                ("ambientika/%s/set/fan_speed" % MASTER, "Medium")])
        self.assertEqual(self.send(MASTER, manual="0")[0], [("ambientika/%s/set/operating_mode" % MASTER, "Off")])

    def test_running_returns_to_last_mode(self):
        self.assertEqual(self.send(MASTER, running="1")[0], [("ambientika/%s/set/operating_mode" % MASTER, "Night")])
        self.assertEqual(self.send(MASTER, running="0")[0], [("ambientika/%s/set/operating_mode" % MASTER, "Off")])

    def test_levels(self):
        self.assertEqual(self.send(MASTER, humidity_level="0")[0], [("ambientika/%s/set/humidity_level" % MASTER, "Dry")])
        self.assertEqual(self.send(MASTER, light_sensor_level="3")[0], [("ambientika/%s/set/light_sensor_level" % MASTER, "Medium")])
        self.assertEqual(self.send(MASTER, light_sensor_level="0")[2], ["light_sensor_level: 0"])

    def test_slave_commands_go_to_the_master_but_the_filter_reset_does_not(self):
        self.assertEqual(self.send(SLAVE, operating_mode="Off")[0], [("ambientika/%s/set/operating_mode" % MASTER, "Off")])
        self.assertEqual(self.send(SLAVE, reset_filter="1")[0], [("ambientika/%s/set/reset_filter" % SLAVE, "PRESS")])

    def test_invalid_values_send_nothing(self):
        for params in ({"operating_mode": "Boost"}, {"operating_mode": "12"}, {"fan_speed": "0"}, {"fan_speed": "4"},
                       {"manual": "4"}, {"humidity_level": "3"}, {"something": "1"}):
            sent, done, errors = self.send(MASTER, **params)
            self.assertEqual((sent, done), ([], []), params)
            self.assertTrue(errors, params)

    def test_unknown_unit_and_no_broker(self):
        self.assertEqual(self.send("FFFFFFFFFFFF", operating_mode="Off")[2], ["unknown unit FFFFFFFFFFFF"])
        gw = gateway()
        gw.connected = False
        self.assertEqual(gw.command(MASTER, {"operating_mode": "Off"}), ([], ["no connection to the MQTT broker"]))
        self.assertEqual(gw.client.sent, [])


class Loxone(unittest.TestCase):
    BASE = "http://192.168.1.50:8099"

    def test_every_recognition_finds_its_value(self):
        gw = gateway()
        unit = gw.units[MASTER]
        text = gw.lox_lines(unit.numbers())
        values = dict(line.split("=") for line in text.split("\r\n") if line)
        for lang in g.LANGS:
            doc = xml.dom.minidom.parseString(gw.lox_vi(self.BASE, unit, lang).encode("utf-8")).documentElement
            self.assertEqual(doc.getAttribute("Address"), "%s/loxone/%s/state" % (self.BASE, MASTER))
            self.assertEqual(doc.getAttribute("Title"), "Ambientika Flur & Küche")
            cmds = doc.getElementsByTagName("VirtualInHttpCmd")
            self.assertEqual(len(cmds), 14)
            for cmd in cmds:
                key = re.fullmatch(r"\\i(.+)\\i\\v", cmd.getAttribute("Check")).group(1)
                # Loxone jumps behind the FIRST occurrence of the text and reads the number there
                number = re.match(r"-?\d+(?:\.\d+)?", text[text.index(key) + len(key):]).group(0)
                self.assertEqual(number, values[key[:-1]], (lang, key))

    def test_outputs(self):
        gw = gateway()
        for lang in g.LANGS:
            doc = xml.dom.minidom.parseString(gw.lox_vo(self.BASE, gw.units[MASTER], lang).encode("utf-8")).documentElement
            self.assertEqual(doc.getAttribute("Address"), self.BASE)
            cmds = doc.getElementsByTagName("VirtualOutCmd")
            self.assertEqual([c.getAttribute("ID") for c in cmds], [str(i) for i in range(1, 14)])
            for c in cmds:
                self.assertTrue(c.getAttribute("CmdOn").startswith("/loxone/%s/set?" % MASTER))
                self.assertEqual("<v>" in c.getAttribute("CmdOn"), c.getAttribute("Analog") == "true")

    def test_lines_use_crlf_and_utf8(self):
        gw = gateway()
        vi = gw.lox_vi(self.BASE, gw.units[MASTER], "de")
        self.assertNotIn("\n", vi.replace("\r\n", ""))
        self.assertIn("Lüfterstufe", vi)
        self.assertIn("Flur &amp; Küche", vi)


class OpenHab(unittest.TestCase):
    def test_files_fit_together(self):
        gw = gateway()
        things, items, sitemap = gw.oh_things("192.168.1.10", "en"), gw.oh_items("en"), gw.oh_sitemap("en")
        self.assertEqual(things.count("Thing topic "), 2)
        self.assertEqual(things.count("{"), things.count("}"))
        self.assertIn('host="192.168.1.10"', things)
        channels = set(re.findall(r"Type \w+ : (\w+) ", things))
        for serial, channel in re.findall(r'channel="mqtt:topic:ambientika:(\w+):(\w+)"', items):
            self.assertIn(channel, channels)
            self.assertIn("Thing topic %s " % serial, things)
        names = set(re.findall(r"^(?:String|Number|Switch)(?::\w+)? (\w+) ", items, re.M))
        for name in re.findall(r"item=(\w+)", sitemap):
            self.assertIn(name, names)
        self.assertEqual(len(names), len(re.findall(r"channel=", items)))     # item names are unique


class Knx(unittest.TestCase):
    def test_addresses_and_file_for_the_ets(self):
        import os
        import tempfile
        os.environ["KNX_STATE_FILE"] = os.path.join(tempfile.mkdtemp(), "knx.json")
        from knx_link import BLOCK, KnxLink, encode
        gw = gateway()
        knx = KnxLink(gw)
        rows = knx.table("en")
        addresses = [r[2] for r in rows]
        self.assertEqual(len(addresses), len(set(addresses)))
        first, second = sorted(gw.units, key=lambda s: knx.block(s))
        self.assertEqual(knx.ga(first, 1), "5/0/1")
        self.assertEqual(knx.ga(second, 1), "5/0/%d" % (BLOCK + 1))
        again = KnxLink(gw)                                   # a restart keeps the blocks
        self.assertEqual(again.index, knx.index)
        csv = knx.ets_csv("en").split("\r\n")
        self.assertEqual(csv[0].split(";")[0:2], ['"Group name"', '"Address"'])
        self.assertTrue(any(line.endswith('"DPST-9-1";"Auto"') for line in csv))
        self.assertEqual(encode("1.001", 1).value, 1)
        self.assertEqual(encode("5.010", 3).value, (3,))
        self.assertIsNone(encode("5.010", 999))

    def test_a_full_main_group_gives_no_invalid_addresses(self):
        import os
        import tempfile
        os.environ["KNX_STATE_FILE"] = os.path.join(tempfile.mkdtemp(), "knx.json")
        os.environ["KNX_FIRST_MIDDLE_GROUP"] = "7"              # room for 12 units only
        try:
            from knx_link import KnxLink
            gw = gateway()
            for i in range(20):
                gw._handle("ambientika/UNIT%04d/state" % i, json.dumps(STATE))
            knx = KnxLink(gw)
            self.assertEqual(knx.capacity, 12)
            rows = knx.table("en")
            for room, title, ga, dpt, direction in rows:
                main, middle, sub = (int(x) for x in ga.split("/"))
                self.assertTrue(0 <= main <= 31 and 0 <= middle <= 7 and 0 <= sub <= 255, ga)
            self.assertEqual(len(knx.index), 12)
            self.assertEqual(len(set(r[2] for r in rows)), len(rows))
            self.assertEqual(sum(1 for s in gw.units if knx.block(s) is None), len(gw.units) - 12)
            os.environ["KNX_FIRST_MIDDLE_GROUP"] = "8"
            self.assertRaises(ValueError, KnxLink, gw)
            os.environ["KNX_FIRST_MIDDLE_GROUP"] = "x"
            self.assertRaises(ValueError, KnxLink, gw)
        finally:
            del os.environ["KNX_FIRST_MIDDLE_GROUP"]


if __name__ == "__main__":
    unittest.main()
