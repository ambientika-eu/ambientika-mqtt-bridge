🌐 [EN](README.md) · **DE** · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; das zum Patent angemeldete AI Neural Control System (aktiver Radonschutz und Taupunktsteuerung der Lüftung).

# Ambientika – Anleitung für Loxone

Diese Anleitung zeigt, wie Sie Ambientika SMART und OFFICE mit einem **Loxone Miniserver** verbinden. Verwendet werden die [Ambientika MQTT Bridge](../../README.md) und das MQTT-Plugin von Loxone Config.

## Der schnelle Weg: fertige Vorlagen

Das [Ambientika Gateway](../../gateway/README.de.md) erzeugt die Vorlagen für Loxone Config für Ihre Geräte: virtuelle HTTP-Eingänge für alle Werte und virtuelle Ausgänge für alle Befehle, die Adresse ist schon eingetragen. Sie importieren zwei Dateien pro Gerät. Das funktioniert mit jedem Miniserver, auch ohne MQTT-Plugin und ohne dessen Grenze von 16 Subscriptions.

Starten Sie es mit `docker compose --profile gateway up -d --build`, öffnen Sie `http://<server>:8099` und laden Sie dort die Vorlagen herunter. Der Rest dieser Anleitung beschreibt den Weg von Hand mit dem MQTT-Plugin.

## Aufbau

```
Ambientika Geräte (WLAN)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / Heimserver, immer eingeschaltet)
        |
        v
MQTT broker             (z. B. Mosquitto, kann auf demselben Rechner laufen)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

Die Bridge liest und steuert die Geräte über die Ambientika Cloud und braucht daher Internet. Kabel zu den Geräten sind nicht nötig. Es geht auch komplett ohne Cloud, siehe [Ohne Cloud](#local).

## Voraussetzungen

1. Die Geräte sind **in der Ambientika App eingerichtet** und laufen dort.
2. Die **Ambientika MQTT Bridge** und ein **MQTT-Broker** laufen, siehe „Quick Start“ in der [Hauptanleitung](../../README.md). Die Compose-Datei dort startet beides.
3. Ein **Loxone Miniserver, der das MQTT-Plugin unterstützt**. Der Miniserver Gen. 1 unterstützt es nicht, siehe [Loxone-Dokumentation](https://www.loxone.com/dede/kb/mqtt/).
4. Eine Version von **Loxone Config**, die das MQTT-Plugin enthält.

Das Plugin verbindet sich mit einem Broker und erlaubt je Miniserver **16 Abonnements (Subscriptions) und 16 Publishes**. Ein Abonnement je Gerät reicht, weil alle Werte in einer Nachricht ankommen.

### Seriennummer

Ersetzen Sie in allen Topics `<serial>` durch die Seriennummer Ihres Geräts. Die Bridge schreibt die Seriennummern beim Start ins Protokoll (`docker compose logs ambientika-bridge`). `ambientika` ist das voreingestellte Präfix (`MQTT_TOPIC_PREFIX`).

### Gekoppelte Geräte

Die Geräte einer Zone laufen gemeinsam mit ihrem **Master**. Abonnieren Sie je Zone den Master und senden Sie Befehle nur an den Master, die Slaves folgen.

---

## Schritt 1: MQTT-Plugin hinzufügen

1. **Loxone Config** öffnen und mit dem Miniserver verbinden.
2. Unter **Netzwerkperipherie** das Plugin **MQTT** hinzufügen.
3. Einstellungen eintragen:

| Einstellung | Wert |
|---------|-------|
| Broker address | IP-Adresse Ihres MQTT-Brokers, z. B. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | ein Name, den kein anderer MQTT-Client verwendet, z. B. `loxone-miniserver` |
| Username / Password | wie im Broker eingerichtet; leer, wenn er anonymen Zugriff erlaubt |

4. In den Miniserver speichern und den **Onlinestatus** des Plugins prüfen.

---

## Schritt 2: Werte empfangen

Legen Sie unter dem Plugin für jedes Gerät (bei einer Zone: für den Master) ein **Abonnement (Subscription)** an:

| Objekt | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Es liefert einen Text wie diesen (gekürzt):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Zahlen: Baustein Befehlserkennung

Verbinden Sie das Abonnement mit dem Texteingang **T** eines Bausteins **Befehlserkennung**, je Wert ein Baustein. Tragen Sie in den Eigenschaften dieses Muster ein:

| Wert | Befehlserkennung | Ergebnis |
|-------|---------------------|--------|
| Temperatur | `\i"temperature": \i\v` | °C |
| Luftfeuchtigkeit | `\i"humidity": \i\v` | % |
| Betriebsart | `\i"operating_mode_num": \i\v` | 0 - 11, siehe Tabelle in Schritt 3 |
| Lüfterstufe | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Luftqualität | `\i"air_quality_num": \i\v` | 4 = sehr gut, 3 = gut, 2 = mittel, 1 = mäßig, 0 = schlecht |
| Filter | `\i"filter_status_num": \i\v` | 0 = gut, 1 = mittel, 2 = schlecht (Filterwartung fällig) |

Anführungszeichen, Doppelpunkt und das Leerzeichen danach bitte genau so übernehmen.

Ein Feld ist `null`, solange es dafür keine Zahl gibt, zum Beispiel `fan_speed_num`, während das Gerät in seiner eigenen Nachtstufe läuft.

### 2.2 - Ja/Nein-Werte: Baustein Status

Die Befehlserkennung liest Zahlen, aber kein `true` und `false`. Verbinden Sie das Abonnement dafür mit einem Eingang des Bausteins **Status** und verwenden Sie den Operator `*=` (enthält):

| Bedingung | Statuswert |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| sonst | 0 |

Der Ausgang **Val** ist dann 1, solange der Feuchtealarm aktiv ist. Das geht mit jedem Text der Nachricht, z. B. `"fan_speed": "Night"`.

### 2.3 - Läuft die Bridge? (optional)

| Objekt | Topic | Text |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Werten Sie den Text mit einem Status-Baustein aus (I1 `==` `online`).

---

## Schritt 3: Befehle senden

Legen Sie unter dem Plugin für jeden Befehl ein **Publish** an:

| Befehl | Topic | Mögliche Texte |
|--------|-------|----------------|
| Betriebsart | `ambientika/<serial>/set/operating_mode` | siehe Tabelle unten |
| Lüfterstufe | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Feuchteschwelle | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Dämmerungssensor | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Filter-Reset | `ambientika/<serial>/set/reset_filter` | beliebiger Text, z. B. `1` |

Der Text wird so gesendet, wie er ist, ohne Anführungszeichen. Groß- und Kleinschreibung beachten.

In `Smart` und `Auto` wählt das Gerät die Lüfterstufe selbst. Um die Stufe in Loxone vorzugeben, verwenden Sie sie zusammen mit `ManualHeatRecovery`.

### Betriebsarten

| `operating_mode_num` | Zu sendender Text | Bedeutung |
|---|---|---|
| 0 | `Smart` | SMART Modus, das Gerät regelt sich über seine Sensoren selbst (empfohlen) |
| 1 | `Auto` | Automatik |
| 2 | `ManualHeatRecovery` | Wärmerückgewinnung mit der gewählten Stufe |
| 3 | `Night` | Nachtmodus |
| 4 | `AwayHome` | Außer Haus |
| 5 | `Surveillance` | Überwachung |
| 6 | `TimedExpulsion` | 20 Minuten Abluft, danach zurück in die vorherige Betriebsart |
| 7 | `Expulsion` | Dauerhaft Abluft |
| 8 | `Intake` | Dauerhaft Zuluft |
| 9 | `MasterSlaveFlow` | Gleichbleibender Luftstrom vom Master zum Slave |
| 10 | `SlaveMasterFlow` | Gleichbleibender Luftstrom vom Slave zum Master |
| 11 | `Off` | Aus |

### Von der Zahl zum Text: Baustein Status

Loxone-Bausteine arbeiten meist mit Zahlen, die Bridge erwartet einen Text. Der Baustein **Status** übersetzt: Verbinden Sie seinen Textausgang **Txt** mit dem Publish. Beispiel mit einem Baustein **Radiotasten** für die App:

| Bedingung | Statustext |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Mehrere Werte in einem Befehl

Betriebsart und Stufe können auch gemeinsam gesendet werden, als JSON-Objekt an das Topic `ambientika/<serial>/set`. Dafür reicht ein einziges Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Schritt 4: Beispiele

Im SMART Modus regeln sich die Geräte selbst. Am meisten bringt Loxone dort, wo es etwas weiß, das die Geräte nicht wissen können.

**Im Bad auf Tastendruck absaugen**

    [Taster] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

Das Gerät saugt 20 Minuten ab und kehrt dann von selbst in die vorherige Betriebsart zurück.

**Nacht und Tag**

    [Nacht] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Tag] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Filterwartung als Benachrichtigung**

    [Subscription .../state] -> [Befehlserkennung filter_status_num] -> [= 2] -> [Benachrichtigung]

Verbinden Sie empfangene Werte bitte nicht direkt wieder mit einem Publish desselben Geräts, sonst überschreibt Loxone Änderungen aus der App oder von der Fernbedienung.

---

<a id="local"></a>
## Ohne Cloud (für Power-User)

Alles in dieser Anleitung geht auch **komplett ohne die Ambientika Cloud**, unabhängig von unseren Servern: mit der [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) im lokalen Modus. Die Geräte sprechen dann direkt mit Ihrem Heimserver.

1. Die Geräte einmal in der Ambientika App einrichten, mit Zonen, Master und Slave.
2. Im Ordner der Local App die Datei `.env` aus `env.local.example.txt` anlegen und diese Zeile ergänzen: `HA_DISCOVERY_PROFILE=addon`
3. Die MQTT Bridge beenden und stattdessen die Local App im lokalen Modus starten: `docker compose -f docker-compose.local.yml up -d --build`
4. Die Geräte auf den Heimserver umleiten, wie hier beschrieben: [Lokaler Betriebsmodus ohne Server](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.de.md)

Die lokale Bridge verwendet dann dieselben Topics, Werte und Befehle wie in dieser Anleitung. Drei Unterschiede gibt es:

- Betriebsart und Stufe getrennt senden, den gemeinsamen JSON-Befehl gibt es dort nicht.
- Der Status von NeuraCell-X&reg; liegt auf diesem Topic, ohne das Feld `override_active`: `ambientika/neuracell/addon_state`
- Die Geräte bekommen keine Wetterdaten vom Server.

---

## NeuraCell-X&reg;

Mit einem Ambientika Radon-Messgerät oder der Taupunktsteuerung veröffentlicht NeuraCell-X&reg; (zum Patent angemeldet) seinen Status als JSON. Legen Sie ein **Abonnement** mit dem Topic `ambientika/neuracell/state` an:

| Wert | Baustein | Muster oder Bedingung |
|-------|-------|----------------------|
| Radonschutz aktiv | Status | I1 `*=` `"radon_protection": true` |
| Lüftung pausiert, Außenluft zu feucht | Status | I1 `*=` `"dewpoint_block": true` |
| Irgendein Schutz aktiv | Status | I1 `*=` `"override_active": true` |
| Radonwert in Bq/m³ | Befehlserkennung | `\i"radon": \i\v` |
| Taupunkt innen in °C | Befehlserkennung | `\i"indoor_dew_point": \i\v` |
| Taupunkt außen in °C | Befehlserkennung | `\i"outdoor_dew_point": \i\v` |

Solange der Radonschutz aktiv ist, regelt NeuraCell-X&reg; die Lüfter so, dass im Raum eine Überdruckzone entsteht. In dieser Zeit gesendete Betriebsarten werden übernommen, sobald der Schutz endet (die 20-Minuten-Abluft wird nicht nachgeholt).

*NeuraCell-X&reg; ist eine eingetragene Marke von S&uuml;dwind / Ambientika. Zum Patent angemeldet.*

---

## Gut zu wissen

- **Verzögerung:** Die Bridge liest die Geräte alle 30 Sekunden (`POLL_INTERVAL`), Loxone wertet ein Abonnement höchstens alle 2 Sekunden aus. Eine Änderung in der App erscheint in Loxone daher nach kurzer Zeit.
- **Befehle nicht speichern lassen:** Der Broker würde einen gespeicherten Befehl (*retain*) bei jedem Start der Bridge erneut ausliefern. Lassen Sie *retain* für die Topics unter `/set` ausgeschaltet.
- **Bezeichnungen in Loxone Config** können je nach Version und Sprache leicht abweichen.

## Fehlersuche

| Problem | Lösung |
|---------|----------|
| Das Plugin ist nicht online | IP-Adresse, Port, Benutzername und Passwort des Brokers prüfen; die Client-ID darf nur einmal vorkommen |
| Das Abonnement bleibt leer | Seriennummer im Topic mit dem Protokoll der Bridge vergleichen; prüfen, ob die Bridge läuft |
| Der Text kommt an, die Befehlserkennung zeigt aber 0 | Muster mit der Tabelle vergleichen, auch das Leerzeichen nach dem Doppelpunkt |
| Ein Befehl hat keine Wirkung | Im Protokoll der Bridge steht `Command received` mit dem angekommenen Text. Fehlt die Zeile, das Topic prüfen; folgt `Invalid value`, die Schreibweise prüfen |
| Ein gekoppeltes Gerät folgt nicht | Befehl an den Master der Zone senden |

So sehen Sie unabhängig von Loxone, was die Bridge sendet:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Alle Topics, Werte und Einstellungen: [Hauptanleitung](../../README.md#mqtt-topics) (Englisch)
