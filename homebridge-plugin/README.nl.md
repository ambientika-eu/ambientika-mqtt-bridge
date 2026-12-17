🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · **NL** · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — het AI Neural Control System waarvoor patent is aangevraagd (actieve radonbescherming en ventilatie op basis van het dauwpunt).

# homebridge-ambientika

**Apple Home voor Ambientika-ventilatietoestellen**

Deze [Homebridge](https://homebridge.io)-plug-in brengt Ambientika SMART en OFFICE naar de Woning-app van Apple. Hij werkt samen met de [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): de bridge leest en bestuurt de units, de plug-in toont ze in HomeKit.

## Wat er in de Woning-app verschijnt

Elke unit van uw Ambientika-account verschijnt vanzelf, als luchtreiniger met de naam van de kamer:

| In de Woning-app | Functie |
|---|---|
| Aan / Uit | Uit is de modus Off. Aan gaat terug naar de laatste modus, naar Smart als die er niet is. |
| Automatisch / Handmatig | Automatisch is de SMART-modus: de unit regelt zichzelf met zijn sensoren. Handmatig is warmteterugwinning in de gekozen ventilatorstand. |
| Ventilatorstand | Laag, midden, hoog (33 / 66 / 100 %). Wie een stand kiest, schakelt naar handmatige warmteterugwinning, omdat de unit in de SMART-modus zelf de stand kiest. |
| Luchtvochtigheid, temperatuur, luchtkwaliteit | De waarden van de sensoren in de unit. |
| Filter | Geeft aan wanneer het filteronderhoud nodig is. |
| NeuraCell-X® | Een eigen accessoire met twee sensoren: radonbescherming actief, ventilatie gepauzeerd door de dauwpuntregeling. |

**Gekoppelde units:** een Slave werkt samen met de Master van zijn zone. Wat u op de tegel van een Slave instelt, gaat naar zijn Master.

**Geen reactie:** verschijnt zolang een unit of de bridge offline is, in plaats van waarden die niet meer kloppen.

## Voorwaarden

1. De units zijn **ingesteld in de Ambientika-app** en werken daar.
2. [Homebridge](https://homebridge.io) 1.6 of nieuwer, ook 2.x.
3. De [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) en een MQTT-broker draaien.

## Installatie

1. Open de Homebridge-interface en ga naar **Plugins**.
2. Zoek **homebridge-ambientika** en installeer de plug-in.
3. Vul in de instellingen van de plug-in het adres van uw MQTT-broker in, met gebruikersnaam en wachtwoord als de broker daarom vraagt.
4. Start Homebridge opnieuw. De units verschijnen in de Woning-app.

Zonder interface: installeer de plug-in met npm en voeg het platform toe aan `config.json`:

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

| Optie | Standaard | Betekenis |
|---|---|---|
| `mqttHost` | `localhost` | Hostnaam of IP-adres van de MQTT-broker |
| `mqttPort` | `1883` | Poort van de MQTT-broker |
| `mqttUsername`, `mqttPassword` | | Inloggegevens van de MQTT-broker; leeg als toegang zonder is toegestaan |
| `topicPrefix` | `ambientika` | Topicvoorvoegsel van de bridge; alleen wijzigen als het daar is gewijzigd |
| `discoveryPrefix` | `homeassistant` | Hier leest de plug-in de kamernamen van nieuwe units (discovery-voorvoegsel van de bridge) |

## Siri

Siri begrijpt de gebruikelijke opdrachten, bijvoorbeeld:

- "Hé Siri, zet de ventilatie uit."
- "Hé Siri, wat is de luchtvochtigheid in de slaapkamer?"

## Google Home en Amazon Alexa

Gebruik voor Google Home en Amazon Alexa [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): daar zijn de ventilator met zijn standen en de sensoren beschikbaar. De Homebridge-uitbreidingen voor Google en Alexa geven van een luchtreiniger maar een deel door: `homebridge-alexa` aan/uit en de temperatuur, `homebridge-gsh` de temperatuur en de luchtvochtigheid.

## Met of zonder cloud

De Ambientika MQTT Bridge leest en bestuurt de units via de Ambientika-cloud en heeft daarom internet nodig.

Voor power-users die onafhankelijk van onze servers willen zijn: de plug-in werkt ongewijzigd met de [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in de lokale modus (`HA_DISCOVERY_PROFILE=addon`). De units communiceren dan rechtstreeks met uw thuisserver, volledig zonder cloud. Gebruik in de lokale modus bij een gekoppelde zone de tegel van de Master.

## Problemen oplossen

| Probleem | Oplossing |
|---|---|
| Er verschijnt geen unit | Controleer het adres en de inloggegevens van de MQTT-broker in de instellingen van de plug-in, en of de bridge draait. In het Homebridge-logboek staat `Connected to MQTT broker`. |
| Een unit toont "Geen reactie" | De unit of de bridge is offline. Controleer de unit in de Ambientika-app en het logboek van de bridge. |
| Een unit heet `Ambientika <serial>` | De kamernaam was nog niet beschikbaar toen de unit werd toegevoegd. Wijzig de naam in de Woning-app. |

## Licentie

MIT

*NeuraCell-X&reg; is een geregistreerd handelsmerk van S&uuml;dwind / Ambientika. Patent aangevraagd.*
