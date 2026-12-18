🌐 [EN](README.md) · **DE**

# Ambientika Gateway

**Fertige Anbindungen für Ambientika SMART und OFFICE: Loxone, openHAB und KNX.**

Das Gateway ist ein kleiner Dienst für Ihren Heimserver (Raspberry Pi, NAS, Mini-PC). Es liest die Werte der
[Ambientika MQTT Bridge](../README.md) von Ihrem MQTT-Broker und stellt sie so bereit, wie das jeweilige System sie
braucht. Auf seiner Startseite `http://<Ihr Server>:8099` sehen Sie Ihre Geräte und laden alles Nötige herunter.
Die Seite gibt es in 12 Sprachen.

| System | Was Sie bekommen |
|---|---|
| **Loxone** | Zwei Vorlagen pro Gerät für Loxone Config (Virtuelle HTTP-Eingänge und Virtuelle Ausgänge), die Adresse ist schon eingetragen. Funktioniert mit jedem Miniserver, auch ohne MQTT-Plugin. |
| **openHAB** | Die Dateien `ambientika.things`, `ambientika.items` und `ambientika.sitemap` für Ihre Geräte, mit den Raumnamen. |
| **KNX** | Jedes Gerät als Gruppenadressen auf Ihrem KNX-Bus, über eine KNX-IP-Schnittstelle oder einen KNX-IP-Router, mit einer Datei der Adressen für die ETS. |
| **Alles andere** | Alle Werte als JSON, Befehle per HTTP. |

```
Ambientika-Geräte ── Ambientika-Cloud ── MQTT Bridge ──┐
                                                       ├── MQTT-Broker ── Gateway ──┬── Loxone Miniserver (HTTP)
Ambientika-Geräte ── Local App, lokaler Betrieb ───────┘                            ├── openHAB (Dateien)
                                                                                    └── KNX-Bus (KNXnet/IP)
```

## Starten

Das Gateway ist Teil der `docker-compose.yaml` dieses Repositorys, als Profil `gateway`:

```bash
git clone https://github.com/ambientika-eu/ambientika-mqtt-bridge.git
cd ambientika-mqtt-bridge
cp .env.example .env          # E-Mail-Adresse und Passwort der Ambientika-App eintragen
docker compose --profile gateway up -d --build
```

Danach `http://<Ihr Server>:8099` öffnen. Verwenden Sie dabei die Adresse des Servers in Ihrem Netzwerk, nicht
`localhost`: Die Adresse, mit der Sie die Seite öffnen, wird in die Loxone-Vorlagen eingetragen.

Das Image ist als `ghcr.io/ambientika-eu/ambientika-gateway` veröffentlicht (amd64 und arm64); mit `--build` wird es
stattdessen aus diesem Ordner gebaut. Laufen Bridge und Broker schon, starten Sie das Gateway allein (ohne Repository):

```bash
docker run -d --name ambientika-gateway --restart unless-stopped -p 8099:8099 \
  -e MQTT_HOST=192.168.1.10 -v ambientika_gateway_data:/data \
  ghcr.io/ambientika-eu/ambientika-gateway:latest
```

Ohne Docker: `pip install -r gateway/requirements.txt`, dann `MQTT_HOST=<Broker> python gateway/ambientika_gateway.py`.

## Loxone

1. Auf der Startseite bei einem Gerät **Eingänge** und **Ausgänge** wählen. Sie erhalten `VI_Ambientika_<Raum>.xml`
   und `VO_Ambientika_<Raum>.xml`.
2. In Loxone Config **Virtuelle Eingänge** markieren, die Vorlagen für HTTP-Geräte öffnen und die `VI_`-Datei
   importieren. **Virtuelle Ausgänge** markieren, die Gerätevorlagen öffnen und die `VO_`-Datei importieren.
3. Beide aus den Vorlagen ins Projekt einfügen und in den Miniserver speichern.

Eingänge (alle 30 Sekunden gelesen):

| Eingang | Werte |
|---|---|
| Online, Master | 1 = ja, 0 = nein |
| Temperatur, Luftfeuchtigkeit | Wert des Sensors im Gerät; „Mittelwert“ ist der Durchschnitt über 30 Minuten |
| Luftqualität | 4 = sehr gut, 3 = gut, 2 = mittel, 1 = mäßig, 0 = schlecht |
| Betriebsart | 0 Smart, 1 Auto, 2 ManualHeatRecovery, 3 Night, 4 AwayHome, 5 Surveillance, 6 TimedExpulsion, 7 Expulsion, 8 Intake, 9 MasterSlaveFlow, 10 SlaveMasterFlow, 11 Off |
| Lüfterstufe | 1 = niedrig, 2 = mittel, 3 = hoch |
| Feuchteschwelle | 0 = Dry (trocken), 1 = Normal, 2 = Moist (feucht) |
| Dämmerungssensor | 0 = nicht vorhanden, 1 = aus, 2 = niedrig, 3 = mittel |
| Filter | 0 = gut, 1 = mittel, 2 = Wartung fällig |
| Feuchtealarm, Nacht | 1 = aktiv |

Ausgänge:

| Ausgang | Wirkung |
|---|---|
| Betriebsart (0-11), analog | setzt die Betriebsart mit der Zahl aus der Tabelle oben |
| Lüfterstufe (1-3), analog | setzt die Lüfterstufe. In Smart und Auto wählt das Gerät die Stufe selbst. |
| Manuell (0-3), analog | 0 = aus, 1 bis 3 = Wärmerückgewinnung mit dieser Lüfterstufe |
| Feuchteschwelle (0-2), Dämmerungssensor (1-3), analog | setzen die beiden Schwellen |
| Betriebsart: Smart, Auto, Night, AwayHome, Surveillance, TimedExpulsion, Off | je ein Taster |
| Filter-Reset | setzt die Filteranzeige nach der Wartung zurück |

Ein gekoppelter Slave läuft mit dem Master seiner Zone: Was Sie an einen Slave senden, geht an seinen Master. Die
Vorlage `VI_Ambientika_NeuraCell-X.xml` bringt zusätzlich Radonschutz, Taupunktsperre und den Radonwert.

## openHAB

1. In openHAB das **MQTT Binding** und die **JSONPath Transformation** installieren.
2. Die drei Dateien von der Startseite laden und kopieren: `ambientika.things` nach `conf/things`,
   `ambientika.items` nach `conf/items`, `ambientika.sitemap` nach `conf/sitemaps`.
3. Verlangt Ihr Broker Benutzername und Passwort, tragen Sie das Passwort in `ambientika.things` ein (`CHANGE_ME`).

Die Things-Datei nennt den Broker mit der Adresse, mit der Sie die Startseite geöffnet haben. Eine andere Adresse:
`http://<Ihr Server>:8099/openhab/ambientika.things?broker=<Adresse des Brokers>`. Kommt ein Gerät dazu, laden Sie
die Dateien neu.

## KNX

KNX-Schnittstelle in der `.env` einschalten und das Gateway neu starten:

```
KNX_ENABLED=true
KNX_GATEWAY_IP=192.168.1.20      # Adresse Ihrer KNX-IP-Schnittstelle oder Ihres KNX-IP-Routers
```

Die Startseite zeigt dann die Gruppenadressen jedes Geräts und bietet sie als Datei für die ETS an
(**Gruppenadressen → Importieren**, Format CSV 1/1, Trennzeichen Semikolon). Verknüpfen Sie die Adressen in der ETS
wie gewohnt mit Ihren Tastern, Anzeigen und Logiken.

Jedes Gerät erhält einen Block von 20 Adressen in der Hauptgruppe 5 (`KNX_MAIN_GROUP`): das erste Gerät `5/0/1` bis
`5/0/20`, das zweite `5/0/21` bis `5/0/40`, zwölf Geräte pro Mittelgruppe. Die Blöcke werden gespeichert, die
Adressen bleiben also gleich.

| Adresse im Block | Funktion | Typ | Richtung |
|---|---|---|---|
| 1 / 2 | Ein / Aus, Status | 1.001 | schreiben / lesen |
| 3 / 4 | Betriebsart (0-11), Status | 5.010 | schreiben / lesen |
| 5 / 6 | Lüfterstufe (1-3), Status | 5.010 | schreiben / lesen |
| 7 | Manuell (0-3): 0 = aus, 1 bis 3 = Wärmerückgewinnung mit dieser Lüfterstufe | 5.010 | schreiben |
| 8 | Temperatur | 9.001 | lesen |
| 9 | Luftfeuchtigkeit | 9.007 | lesen |
| 10 | Luftqualität (0-4) | 5.010 | lesen |
| 11 | Filterwartung fällig | 1.005 | lesen |
| 12 | Feuchtealarm | 1.005 | lesen |
| 13 | Online | 1.011 | lesen |
| 14 | Filter-Reset | 1.017 | schreiben |
| 15 / 16 | Feuchteschwelle (0-2), Status | 5.010 | schreiben / lesen |
| 17, 18, 19 | Betriebsart Smart, Night, AwayHome (1 senden) | 1.017 | schreiben |

NeuraCell-X®: `5/0/241` Radonschutz aktiv, `5/0/242` Taupunktsperre aktiv, `5/0/243` Radonwert in Bq/m³ (7.001).

Statuswerte werden bei Änderung gesendet, einmal pro Stunde (`KNX_RESEND_MINUTES`) und auf eine Leseanfrage.

Verbindung: Mit `KNX_GATEWAY_IP` baut das Gateway einen KNXnet/IP-Tunnel zu dieser Schnittstelle auf. Im
Docker-Netzwerk der Compose-Datei muss die Antwort der Schnittstelle den Weg zurück finden; dafür sorgt
`KNX_ROUTE_BACK=true` (dort voreingestellt). Für KNXnet/IP-Routing (`KNX_CONNECTION=routing`) oder die automatische
Suche nach einer Schnittstelle (ohne `KNX_GATEWAY_IP`) braucht der Container das Netzwerk des Hosts: beim Dienst
`network_mode: host` ergänzen und `MQTT_HOST=127.0.0.1` setzen.

## HTTP

| Adresse | Antwort |
|---|---|
| `/api/units` | alle Geräte mit Name, Rolle, Werten und dem Zustand der Bridge, als JSON |
| `/api/units/<Seriennummer>` | ein Gerät |
| `/api/units/<Seriennummer>/set?operating_mode=Night` | ein Befehl; mehrere auf einmal mit `&` |
| `/loxone/<Seriennummer>/state` | die Werte als Zeilen `Name=Wert` |
| `/loxone/<Seriennummer>/set?fan_speed=2` | dieselben Befehle, Antwort `OK` |
| `/health` | `ok`, solange der MQTT-Broker verbunden ist |

Befehle: `operating_mode` (Name oder 0-11), `fan_speed` (`Low`, `Medium`, `High` oder 1-3), `manual` (0-3), `running`
(0 = aus, 1 = zurück zur letzten Betriebsart), `humidity_level` (`Dry`, `Normal`, `Moist` oder 0-2),
`light_sensor_level` (`Off`, `Low`, `Medium` oder 1-3), `reset_filter=1`.

## Einstellungen

| Variable | Standard | Bedeutung |
|---|---|---|
| `MQTT_HOST`, `MQTT_PORT` | `mosquitto`, `1883` | der MQTT-Broker, den die Bridge nutzt |
| `MQTT_USER`, `MQTT_PASSWORD` | | Anmeldung am Broker |
| `MQTT_PUBLIC_HOST` | | Adresse des Brokers, die in die openHAB-Dateien geschrieben wird, falls openHAB ihn unter einer anderen erreicht |
| `MQTT_TOPIC_PREFIX` | `ambientika` | Topic-Präfix der Bridge |
| `DISCOVERY_PREFIX` | `homeassistant` | von dort werden die Raumnamen gelesen |
| `HTTP_PORT` | `8099` | Port der Startseite |
| `HTTP_USER`, `HTTP_PASSWORD` | | schützt das Gateway mit einer Anmeldung (in Compose: `GATEWAY_USER`, `GATEWAY_PASSWORD`). Die Loxone-Vorlagen enthalten sie dann in ihrer Adresse. |
| `PUBLIC_URL` | | Adresse, die in die Vorlagen eingetragen wird, falls sie von der im Browser abweicht (in Compose: `GATEWAY_PUBLIC_URL`) |
| `KNX_ENABLED` | `false` | schaltet die KNX-Schnittstelle ein |
| `KNX_GATEWAY_IP`, `KNX_GATEWAY_PORT` | , `3671` | KNX-IP-Schnittstelle oder KNX-IP-Router |
| `KNX_CONNECTION` | | `tunneling`, `tunneling_tcp`, `routing` oder `automatic`; leer = Tunnel, wenn eine Adresse angegeben ist, sonst automatisch |
| `KNX_ROUTE_BACK` | `false` | `true`, wenn das Gateway hinter NAT läuft (Docker-Netzwerk) |
| `KNX_LOCAL_IP`, `KNX_INDIVIDUAL_ADDRESS` | | eigene Netzwerkadresse und KNX-Adresse, für Routing |
| `KNX_MAIN_GROUP`, `KNX_FIRST_MIDDLE_GROUP` | `5`, `0` | wo die Adressblöcke beginnen. Eine Mittelgruppe fasst 12 Geräte, eine Hauptgruppe ab Mittelgruppe 0 also 96; weitere Geräte bleiben über Loxone, openHAB und HTTP erreichbar |
| `KNX_STATE_FILE` | `/data/knx_units.json` | merkt sich den Block jedes Geräts |
| `KNX_RESEND_MINUTES` | `60` | wie oft alle Statuswerte neu gesendet werden; 0 = nur bei Änderung |
| `KNX_RATE_LIMIT` | `10` | höchstens so viele Telegramme pro Sekunde an den Bus; 0 = ohne Begrenzung |
| `KNX_MULTICAST_GROUP` | `224.0.23.12` | Multicast-Adresse für KNXnet/IP-Routing |
| `LOG_LEVEL` | `INFO` | `DEBUG` zeigt jede HTTP-Anfrage |

## Mit oder ohne Cloud

Die Ambientika MQTT Bridge liest und steuert die Geräte über die Ambientika-Cloud und braucht deshalb Internet. Für
Power-User, die von unseren Servern unabhängig sein wollen, gibt es die
[Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app): Im lokalen Betrieb
(`HA_DISCOVERY_PROFILE=addon`) sprechen die Geräte direkt mit Ihrem Heimserver, komplett ohne Cloud. Das Gateway
arbeitet damit unverändert; `MQTT_HOST` zeigt dann auf den Broker der Local App. Im lokalen Betrieb wird ein
gekoppelter Slave über den Eintrag seines Masters gesteuert.

## Sicherheit

Das Gateway arbeitet unverschlüsselt und ist für Ihr Heimnetz gedacht. Machen Sie Port 8099 nicht aus dem Internet
erreichbar. `HTTP_USER` und `HTTP_PASSWORD` schützen es vor anderen Geräten in Ihrem Netzwerk.

## So ist es getestet

- Gegen die echte Bridge mit einer Nachbildung der Ambientika-Cloud: Werte, jeder Eingang der Loxone-Vorlage gegen
  die echte Antwort, jeder Ausgang der Vorlage ausgeführt, Befehle an Slaves, Fehlerfälle, alle 12 Sprachen.
- Gegen die lokale Bridge der Ambientika Local App mit einem simulierten Gerät, ganz ohne Cloud.
- openHAB: die erzeugten Dateien in einem echten openHAB 5.0.1 - Things online, Werte, Befehle, Filter-Reset, Sitemap.
- KNX: gegen einen zweiten KNX-Stack über KNXnet/IP-Routing - Statuswerte, Befehle, Leseanfragen, Neustart.
- Härtetest mit echtem Broker: Raumnamen mit Sonderzeichen in allen Vorlagen und 12 Sprachen, kaputte
  MQTT-Meldungen, ungültige Befehle, Anmeldung, ein Broker, der ausfällt und wiederkommt, 110 Geräte, viele Abfragen
  gleichzeitig.

Noch nicht getestet: der Import der Vorlagen in Loxone Config und ein echter Miniserver, der Import der
Adressdatei in der ETS und eine echte KNX-Anlage. Die Vorlagen folgen dem Format, das das LoxBerry-Projekt für
Loxone Config erzeugt. Bitte melden Sie Ihre Erfahrung als
[Issue](https://github.com/ambientika-eu/ambientika-mqtt-bridge/issues) oder an info@ambientika.eu.

## Versionen

- 1.0.1 - Robuster: Raumnamen mit Zeilenumbruch oder Rückstrich zerstören die openHAB-Dateien nicht mehr, ein
  kaputter Wert (NaN) in einer Meldung blockiert die Seiten nicht mehr, mehr als 96 Geräte ergeben keine ungültigen
  KNX-Gruppenadressen mehr, viele Abfragen im selben Moment werden ohne Wartezeit beantwortet.
- 1.0.0 - Erste Version: Loxone-Vorlagen, openHAB-Dateien, KNX, HTTP.

## Lizenz

MIT – [LICENSE](../LICENSE)

*NeuraCell-X® ist eine eingetragene Marke von Südwind / Ambientika. Patent angemeldet. Loxone, openHAB und KNX sind
Marken ihrer Inhaber; dieses Gateway ist kein Produkt dieser Unternehmen.*
