🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · **DA** · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — det patentanmeldte AI Neural Control System (aktiv radonbeskyttelse og dugpunktsstyret ventilation).

# homebridge-ambientika

**Apple Home til Ambientika-ventilationsenheder**

Dette [Homebridge](https://homebridge.io)-plugin bringer Ambientika SMART og OFFICE ind i Apples app Hjem. Det arbejder sammen med [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): bridgen læser og styrer enhederne, pluginet viser dem i HomeKit.

## Det vises i appen Hjem

Hver enhed på din Ambientika-konto dukker op af sig selv, som luftrenser med rummets navn:

| I appen Hjem | Funktion |
|---|---|
| Tændt / Slukket | Slukket er driftstilstanden Off. Tændt går tilbage til den seneste tilstand, til Smart hvis der ikke er nogen. |
| Automatisk / Manuel | Automatisk er SMART-tilstanden: enheden regulerer sig selv med sine sensorer. Manuel er varmegenvinding på det valgte ventilatortrin. |
| Ventilatortrin | Lav, middel, høj (33 / 66 / 100 %). Vælger du et trin, skiftes der til manuel varmegenvinding, fordi enheden i SMART-tilstand selv vælger trinnet. |
| Luftfugtighed, temperatur, luftkvalitet | Værdierne fra enhedens sensorer. |
| Filter | Viser, når filtervedligeholdelse er nødvendig. |
| NeuraCell-X® | Et tilbehør for sig med to sensorer: radonbeskyttelse aktiv, ventilation sat på pause af dugpunktsstyringen. |

**Koblede enheder:** en Slave kører sammen med zonens Master. Det, du indstiller på en Slaves felt, sendes til dens Master.

**Ingen svar:** vises, så længe en enhed eller bridgen er offline, i stedet for værdier, der ikke længere passer.

## Forudsætninger

1. Enhederne er **sat op i Ambientika-appen** og virker der.
2. [Homebridge](https://homebridge.io) 1.6 eller nyere, også 2.x.
3. [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) og en MQTT-broker kører.

## Installation

1. Åbn Homebridge-brugerfladen, og gå til **Plugins**.
2. Søg efter **homebridge-ambientika**, og installer det.
3. Angiv adressen på din MQTT-broker i pluginets indstillinger, med brugernavn og adgangskode, hvis brokeren kræver det.
4. Genstart Homebridge. Enhederne vises i appen Hjem.

Uden brugerfladen: installer pluginet med npm, og tilføj platformen i `config.json`:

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

| Indstilling | Standard | Betydning |
|---|---|---|
| `mqttHost` | `localhost` | Værtsnavn eller IP-adresse på MQTT-brokeren |
| `mqttPort` | `1883` | MQTT-brokerens port |
| `mqttUsername`, `mqttPassword` | | Login til MQTT-brokeren; tomt, hvis den tillader adgang uden |
| `topicPrefix` | `ambientika` | Bridgens topic-præfiks; skal kun ændres, hvis det er ændret dér |
| `discoveryPrefix` | `homeassistant` | Herfra læser pluginet rumnavnene på nye enheder (bridgens discovery-præfiks) |

## Siri

Siri forstår de sædvanlige kommandoer, for eksempel:

- "Hej Siri, sluk for ventilationen."
- "Hej Siri, hvad er luftfugtigheden i soveværelset?"

## Google Home og Amazon Alexa

Til Google Home og Amazon Alexa bruger du [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): dér er ventilatoren med sine trin og sensorerne tilgængelige. Homebridge-udvidelserne til Google og Alexa giver kun en del af en luftrenser videre: `homebridge-alexa` tænd/sluk og temperaturen, `homebridge-gsh` temperaturen og luftfugtigheden.

## Med eller uden cloud

Ambientika MQTT Bridge læser og styrer enhederne via Ambientika-clouden og kræver derfor internet.

Til avancerede brugere, der vil være uafhængige af vores servere: pluginet virker uændret med [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) i lokal tilstand (`HA_DISCOVERY_PROFILE=addon`). Enhederne kommunikerer så direkte med din hjemmeserver, helt uden cloud. Brug i lokal tilstand Masterens felt til en koblet zone.

## Fejlfinding

| Problem | Løsning |
|---|---|
| Der vises ingen enhed | Kontrollér MQTT-brokerens adresse og login i pluginets indstillinger, og at bridgen kører. I Homebridge-loggen står `Connected to MQTT broker`. |
| En enhed viser "Ingen svar" | Enheden eller bridgen er offline. Kontrollér enheden i Ambientika-appen og bridgens log. |
| En enhed hedder `Ambientika <serial>` | Rumnavnet var ikke tilgængeligt, da enheden blev tilføjet. Omdøb den i appen Hjem. |

## Licens

MIT

*NeuraCell-X&reg; er et registreret varemærke tilhørende S&uuml;dwind / Ambientika. Patentanmeldt.*
