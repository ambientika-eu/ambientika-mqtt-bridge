🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · **NL** · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; het AI Neural Control System waarvoor patent is aangevraagd (actieve radonbescherming en ventilatie op basis van het dauwpunt).

# Ambientika – Node-RED-flow

Deze map bevat een Node-RED-flow om te importeren. Hij toont de waarden van uw Ambientika-units en bestuurt ze via de [Ambientika MQTT Bridge](../../README.md).

## Voorwaarden

1. De units zijn **ingesteld in de Ambientika-app** en werken daar.
2. De **Ambientika MQTT Bridge** en een **MQTT-broker** draaien, zie "Quick Start" in de [hoofdhandleiding](../../README.md). Het compose-bestand start beide.
3. **Node-RED** is geïnstalleerd (los, als add-on in Home Assistant of op een Raspberry Pi).

## De flow importeren

1. Open Node-RED in de browser (meestal `http://localhost:1880`).
2. Menu rechtsboven → **Import**.
3. Kies het bestand [`ambientika-flow.json`](ambientika-flow.json) of plak de inhoud.
4. Dubbelklik op de node **Local MQTT Broker** en vul het adres van uw broker in, met inloggegevens als die er zijn.
5. Klik op **Deploy**.

## Wat de flow bevat

| Onderdeel | Functie |
|---|---|
| Waarden van de units | Leest `ambientika/+/state` en toont modus, ventilatorstand, temperatuur, luchtvochtigheid, luchtkwaliteit en filter van elke unit in de debug-zijbalk. |
| Welke unit de knoppen besturen | De eerste Master die zich meldt. Voor een andere unit vult u het serienummer in de node **Use this unit** in en drukt u op de knop ervan. Kies bij een gekoppelde zone de Master. |
| Bedrijfsmodus | Knoppen voor Smart (aanbevolen), Auto, Nacht, 20 minuten afzuigen en Uit. |
| Ventilatorstand | Low, Medium, High. Wordt samen met handmatige warmteterugwinning verzonden, omdat de unit in Smart en Auto zelf de stand kiest. |
| Vochtdrempel | Dry, Normal, Moist: de drempel van de vochtsensor in de unit. |
| Tijdschema | Voorbeeld: nachtmodus om 22:00, Smart-modus om 07:00. Wijzig de tijden in de twee inject-nodes. |
| Filteronderhoud | Eén melding wanneer het filteronderhoud van een unit nodig wordt. |
| Offline | Een melding wanneer een unit of de bridge offline gaat, en wanneer die weer terug is. |
| NeuraCell-X&reg; | Status van radonbescherming en dauwpuntregeling, met een melding zodra een van beide begint. |

## MQTT-topics die de flow gebruikt

| Topic | Richting | Inhoud |
|---|---|---|
| `ambientika/<serial>/state` | in | alle waarden van een unit (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | in | `online` / `offline` |
| `ambientika/neuracell/state` | in | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | uit | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | uit | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | uit | `Dry`, `Normal`, `Moist` |

Alle topics, waarden en instellingen: [hoofdhandleiding](../../README.md#mqtt-topics) (Engels)

## Meldingen op uw telefoon

De meldingen eindigen in een debug-node. Verbind de uitgang met een node voor Telegram, Pushover of e-mail (bijvoorbeeld `node-red-contrib-telegrambot`) om ze op uw telefoon te ontvangen.

## Met of zonder cloud

De Ambientika MQTT Bridge leest en bestuurt de units via de Ambientika-cloud en heeft daarom internet nodig.

Voor power-users die onafhankelijk van onze servers willen zijn: de flow werkt ongewijzigd met de [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in de lokale modus (`HA_DISCOVERY_PROFILE=addon`). De units communiceren dan rechtstreeks met uw thuisserver, volledig zonder cloud.

## Licentie

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; is een geregistreerd handelsmerk van S&uuml;dwind / Ambientika. Patent aangevraagd.*
