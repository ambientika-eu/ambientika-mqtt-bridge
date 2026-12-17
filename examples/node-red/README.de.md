🌐 [EN](README.md) · **DE** · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; das zum Patent angemeldete AI Neural Control System (aktiver Radonschutz und Taupunktsteuerung der Lüftung).

# Ambientika – Node-RED-Flow

Dieser Ordner enthält einen Node-RED-Flow zum Importieren. Er zeigt die Werte Ihrer Ambientika Geräte und steuert sie über die [Ambientika MQTT Bridge](../../README.md).

## Voraussetzungen

1. Die Geräte sind **in der Ambientika App eingerichtet** und laufen dort.
2. Die **Ambientika MQTT Bridge** und ein **MQTT-Broker** laufen, siehe „Quick Start“ in der [Hauptanleitung](../../README.md). Die Compose-Datei dort startet beides.
3. **Node-RED** ist installiert (eigenständig, als Add-on in Home Assistant oder auf einem Raspberry Pi).

## Flow importieren

1. Node-RED im Browser öffnen (meist `http://localhost:1880`).
2. Menü oben rechts → **Import**.
3. Die Datei [`ambientika-flow.json`](ambientika-flow.json) auswählen oder ihren Inhalt einfügen.
4. Den Knoten **Local MQTT Broker** doppelt anklicken und die Adresse Ihres Brokers eintragen, mit Zugangsdaten, falls er welche hat.
5. Auf **Deploy** klicken.

## Was der Flow enthält

| Teil | Funktion |
|---|---|
| Werte der Geräte | Liest `ambientika/+/state` und zeigt Betriebsart, Lüfterstufe, Temperatur, Luftfeuchtigkeit, Luftqualität und Filter jedes Geräts in der Debug-Seitenleiste. |
| Welches Gerät die Knöpfe steuern | Den ersten Master, der sich meldet. Für ein anderes Gerät die Seriennummer im Knoten **Use this unit** eintragen und dessen Knopf drücken. Bei einer gekoppelten Zone den Master wählen. |
| Betriebsart | Knöpfe für Smart (empfohlen), Auto, Nacht, 20 Minuten Abluft und Aus. |
| Lüfterstufe | Low, Medium, High. Wird zusammen mit manueller Wärmerückgewinnung gesendet, weil das Gerät in Smart und Auto die Stufe selbst wählt. |
| Feuchteschwelle | Dry, Normal, Moist: die Schwelle des Feuchtesensors im Gerät. |
| Zeitplan | Beispiel: Nachtmodus um 22:00, SMART Modus um 07:00. Die Zeiten in den beiden Inject-Knoten ändern. |
| Filterwartung | Eine Meldung, wenn die Filterwartung eines Geräts fällig wird. |
| Offline | Eine Meldung, wenn ein Gerät oder die Bridge offline geht, und wenn es wieder da ist. |
| NeuraCell-X&reg; | Status von Radonschutz und Taupunktsteuerung, mit einer Meldung, sobald eines von beiden beginnt. |

## MQTT-Topics, die der Flow verwendet

| Topic | Richtung | Inhalt |
|---|---|---|
| `ambientika/<serial>/state` | ein | alle Werte eines Geräts (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | ein | `online` / `offline` |
| `ambientika/neuracell/state` | ein | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | aus | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | aus | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | aus | `Dry`, `Normal`, `Moist` |

Alle Topics, Werte und Einstellungen: [Hauptanleitung](../../README.md#mqtt-topics) (Englisch)

## Meldungen aufs Handy

Die Meldungen enden in einem Debug-Knoten. Verbinden Sie deren Ausgang mit einem Knoten für Telegram, Pushover oder E-Mail (zum Beispiel `node-red-contrib-telegrambot`), um sie aufs Handy zu bekommen.

## Mit oder ohne Cloud

Die Ambientika MQTT Bridge liest und steuert die Geräte über die Ambientika Cloud und braucht daher Internet.

Für Power-User, die unabhängig von unseren Servern sein möchten: Der Flow arbeitet unverändert mit der [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) im lokalen Modus (`HA_DISCOVERY_PROFILE=addon`). Die Geräte sprechen dann direkt mit Ihrem Heimserver, komplett ohne Cloud.

## Lizenz

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; ist eine eingetragene Marke von S&uuml;dwind / Ambientika. Zum Patent angemeldet.*
