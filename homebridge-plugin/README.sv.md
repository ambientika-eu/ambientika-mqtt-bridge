🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · **SV** · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — det patentsökta AI Neural Control System (aktivt radonskydd och daggpunktsstyrd ventilation).

# homebridge-ambientika

**Apple Home för Ambientikas ventilationsaggregat**

Det här [Homebridge](https://homebridge.io)-pluginet tar Ambientika SMART och OFFICE till Apples app Hem. Det arbetar tillsammans med [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): bryggan läser och styr aggregaten, pluginet visar dem i HomeKit.

## Det här visas i appen Hem

Varje aggregat i ditt Ambientika-konto dyker upp av sig självt, som luftrenare med rummets namn:

| I appen Hem | Funktion |
|---|---|
| På / Av | Av är driftläget Off. På går tillbaka till det senaste läget, till Smart om det inte finns något. |
| Automatiskt / Manuellt | Automatiskt är SMART-läget: aggregatet reglerar sig självt med sina sensorer. Manuellt är värmeåtervinning med det fläktsteg du väljer. |
| Fläktsteg | Låg, medel, hög (33 / 66 / 100 %). Den som väljer ett steg växlar till manuell värmeåtervinning, eftersom aggregatet i SMART-läget själv väljer steg. |
| Luftfuktighet, temperatur, luftkvalitet | Värdena från aggregatets sensorer. |
| Filter | Visar när filterunderhåll behövs. |
| NeuraCell-X® | Ett eget tillbehör med två sensorer: radonskydd aktivt, ventilationen pausad av daggpunktsstyrningen. |

**Kopplade aggregat:** en Slave arbetar tillsammans med zonens Master. Det du ställer in på panelen för en Slave skickas till dess Master.

**Inget svar:** visas så länge ett aggregat eller bryggan är offline, i stället för värden som inte längre stämmer.

## Förutsättningar

1. Aggregaten är **konfigurerade i Ambientika-appen** och fungerar där.
2. [Homebridge](https://homebridge.io) 1.6 eller senare, även 2.x.
3. [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) och en MQTT-broker är igång.

## Installation

1. Öppna Homebridge-gränssnittet och gå till **Plugins**.
2. Sök efter **homebridge-ambientika** och installera det.
3. Ange adressen till din MQTT-broker i pluginets inställningar, med användarnamn och lösenord om brokern kräver det.
4. Starta om Homebridge. Aggregaten visas i appen Hem.

Utan gränssnittet: installera pluginet med npm och lägg till plattformen i `config.json`:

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

| Alternativ | Standard | Betydelse |
|---|---|---|
| `mqttHost` | `localhost` | Värdnamn eller IP-adress till MQTT-brokern |
| `mqttPort` | `1883` | MQTT-brokerns port |
| `mqttUsername`, `mqttPassword` | | Inloggning till MQTT-brokern; tomt om den tillåter åtkomst utan |
| `topicPrefix` | `ambientika` | Bryggans topic-prefix; ändra bara om du har ändrat det där |
| `discoveryPrefix` | `homeassistant` | Härifrån läser pluginet rumsnamnen för nya aggregat (bryggans discovery-prefix) |

## Siri

Siri förstår de vanliga kommandona, till exempel:

- ”Hej Siri, stäng av ventilationen.”
- ”Hej Siri, vad är luftfuktigheten i sovrummet?”

## Google Home och Amazon Alexa

För Google Home och Amazon Alexa använder du [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): där finns fläkten med sina steg och sensorerna. Homebridge-tilläggen för Google och Alexa för bara vidare en del av en luftrenare: `homebridge-alexa` på/av och temperaturen, `homebridge-gsh` temperaturen och luftfuktigheten.

## Med eller utan moln

Ambientika MQTT Bridge läser och styr aggregaten via Ambientikas moln och behöver därför internet.

För avancerade användare som vill vara oberoende av våra servrar: pluginet fungerar oförändrat med [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) i lokalt läge (`HA_DISCOVERY_PROFILE=addon`). Aggregaten kommunicerar då direkt med din hemserver, helt utan moln. Använd i lokalt läge Masterns panel för en kopplad zon.

## Felsökning

| Problem | Lösning |
|---|---|
| Inget aggregat visas | Kontrollera MQTT-brokerns adress och inloggning i pluginets inställningar, och att bryggan är igång. I Homebridge-loggen står `Connected to MQTT broker`. |
| Ett aggregat visar ”Inget svar” | Aggregatet eller bryggan är offline. Kontrollera aggregatet i Ambientika-appen och bryggans logg. |
| Ett aggregat heter `Ambientika <serial>` | Rumsnamnet var inte tillgängligt när aggregatet lades till. Byt namn i appen Hem. |

## Licens

MIT

*NeuraCell-X&reg; är ett registrerat varumärke som tillhör S&uuml;dwind / Ambientika. Patentsökt.*
