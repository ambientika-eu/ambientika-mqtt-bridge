🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · **DE** · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — das zum Patent angemeldete AI Neural Control System (aktiver Radonschutz und Taupunktsteuerung der Lüftung).

# homebridge-ambientika

**Apple Home für Ambientika Lüftungsgeräte**

Dieses [Homebridge](https://homebridge.io)-Plugin bringt Ambientika SMART und OFFICE in die Apple Home App. Es arbeitet mit der [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) zusammen: Die Bridge liest und steuert die Geräte, das Plugin zeigt sie in HomeKit.

## Was in der Home App erscheint

Jedes Gerät Ihres Ambientika-Kontos erscheint von selbst, als Luftreiniger mit seinem Raumnamen:

| In der Home App | Funktion |
|---|---|
| Ein / Aus | Aus ist die Betriebsart Off. Ein kehrt in die letzte Betriebsart zurück, ohne eine solche in Smart. |
| Automatisch / Manuell | Automatisch ist der SMART Modus: Das Gerät regelt sich über seine Sensoren selbst. Manuell ist Wärmerückgewinnung mit der gewählten Lüfterstufe. |
| Lüfterstufe | Niedrig, mittel, hoch (33 / 66 / 100 %). Wer eine Stufe wählt, schaltet auf manuelle Wärmerückgewinnung, weil das Gerät im SMART Modus die Stufe selbst wählt. |
| Luftfeuchtigkeit, Temperatur, Luftqualität | Die Werte der Sensoren im Gerät. |
| Filter | Zeigt an, wenn die Filterwartung fällig ist. |
| NeuraCell-X® | Ein eigenes Gerät mit zwei Sensoren: Radonschutz aktiv, Lüftung durch die Taupunktsteuerung pausiert. |

**Gekoppelte Geräte:** Ein Slave läuft mit dem Master seiner Zone. Was Sie an der Kachel eines Slaves einstellen, geht an seinen Master.

**Keine Antwort:** erscheint, solange ein Gerät oder die Bridge offline ist, statt Werten, die nicht mehr stimmen.

## Voraussetzungen

1. Die Geräte sind **in der Ambientika App eingerichtet** und laufen dort.
2. [Homebridge](https://homebridge.io) 1.6 oder neuer, auch 2.x.
3. Die [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) und ein MQTT-Broker laufen.

## Installation

1. Die Homebridge-Oberfläche öffnen und zu **Plugins** gehen.
2. Nach **homebridge-ambientika** suchen und installieren.
3. In den Einstellungen des Plugins die Adresse des MQTT-Brokers eintragen, dazu Benutzername und Passwort, falls der Broker sie verlangt.
4. Homebridge neu starten. Die Geräte erscheinen in der Home App.

Ohne Oberfläche: das Plugin mit npm installieren und die Plattform in `config.json` eintragen:

```bash
npm install -g homebridge-ambientika
```

```json
{
  "platforms": [
    {
      "platform": "AmbientikaPlugin",
      "name": "Ambientika",
      "mqttHost": "localhost",
      "mqttPort": 1883,
      "mqttUsername": "",
      "mqttPassword": ""
    }
  ]
}
```

| Einstellung | Standard | Bedeutung |
|---|---|---|
| `mqttHost` | `localhost` | Hostname oder IP-Adresse des MQTT-Brokers |
| `mqttPort` | `1883` | Port des MQTT-Brokers |
| `mqttUsername`, `mqttPassword` | | Zugangsdaten des MQTT-Brokers; leer, wenn er Zugriff ohne erlaubt |
| `topicPrefix` | `ambientika` | Topic-Präfix der Bridge; nur ändern, wenn es dort geändert wurde |
| `discoveryPrefix` | `homeassistant` | Von hier liest das Plugin die Raumnamen neuer Geräte (Discovery-Präfix der Bridge) |

## Siri

Siri versteht die üblichen Befehle, zum Beispiel:

- „Hey Siri, schalte die Lüftung aus.“
- „Hey Siri, wie hoch ist die Luftfeuchtigkeit im Schlafzimmer?“

## Google Home und Amazon Alexa

Für Google Home und Amazon Alexa nehmen Sie [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): Dort stehen der Lüfter mit seinen Stufen und die Sensoren zur Verfügung. Die Homebridge-Erweiterungen für Google und Alexa geben von einem Luftreiniger nur einen Teil weiter: `homebridge-alexa` Ein/Aus und die Temperatur, `homebridge-gsh` die Temperatur und die Luftfeuchtigkeit.

## Mit oder ohne Cloud

Die Ambientika MQTT Bridge liest und steuert die Geräte über die Ambientika Cloud und braucht daher Internet.

Für Power-User, die unabhängig von unseren Servern sein möchten: Das Plugin arbeitet unverändert mit der [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) im lokalen Modus (`HA_DISCOVERY_PROFILE=addon`). Die Geräte sprechen dann direkt mit Ihrem Heimserver, komplett ohne Cloud. Im lokalen Modus bei einer gekoppelten Zone bitte die Kachel des Masters verwenden.

## Fehlersuche

| Problem | Lösung |
|---|---|
| Es erscheint kein Gerät | Adresse und Zugangsdaten des MQTT-Brokers in den Einstellungen des Plugins prüfen, und ob die Bridge läuft. Im Homebridge-Protokoll steht `Connected to MQTT broker`. |
| Ein Gerät zeigt „Keine Antwort“ | Das Gerät oder die Bridge ist offline. Das Gerät in der Ambientika App und das Protokoll der Bridge prüfen. |
| Ein Gerät heißt `Ambientika <serial>` | Der Raumname war beim Hinzufügen noch nicht verfügbar. Das Gerät in der Home App umbenennen. |

## Lizenz

MIT

*NeuraCell-X&reg; ist eine eingetragene Marke von S&uuml;dwind / Ambientika. Zum Patent angemeldet.*
