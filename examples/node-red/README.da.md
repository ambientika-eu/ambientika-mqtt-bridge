🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · **DA** · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; det patentanmeldte AI Neural Control System (aktiv radonbeskyttelse og dugpunktsstyret ventilation).

# Ambientika – Node-RED-flow

Denne mappe indeholder et Node-RED-flow til import. Det viser værdierne fra dine Ambientika-enheder og styrer dem via [Ambientika MQTT Bridge](../../README.md).

## Forudsætninger

1. Enhederne er **sat op i Ambientika-appen** og virker der.
2. **Ambientika MQTT Bridge** og en **MQTT-broker** kører, se "Quick Start" i [hovedvejledningen](../../README.md). Compose-filen starter begge dele.
3. **Node-RED** er installeret (selvstændigt, som tilføjelse i Home Assistant eller på en Raspberry Pi).

## Importér flowet

1. Åbn Node-RED i browseren (som regel `http://localhost:1880`).
2. Menuen øverst til højre → **Import**.
3. Vælg filen [`ambientika-flow.json`](ambientika-flow.json), eller indsæt dens indhold.
4. Dobbeltklik på noden **Local MQTT Broker**, og angiv adressen på din broker, med login, hvis den har et.
5. Klik på **Deploy**.

## Det indeholder flowet

| Del | Funktion |
|---|---|
| Enhedernes værdier | Læser `ambientika/+/state` og viser tilstand, ventilatortrin, temperatur, luftfugtighed, luftkvalitet og filter for hver enhed i fejlsøgningspanelet. |
| Hvilken enhed knapperne styrer | Den første Master, der melder sig. Til en anden enhed angiver du dens serienummer i noden **Use this unit** og trykker på dens knap. Vælg Master til en koblet zone. |
| Driftstilstand | Knapper til Smart (anbefales), Auto, Nat, udsugning i 20 minutter og Slukket. |
| Ventilatortrin | Low, Medium, High. Sendes sammen med manuel varmegenvinding, fordi enheden i Smart og Auto selv vælger ventilatortrinnet. |
| Fugttærskel | Dry, Normal, Moist: tærsklen for enhedens fugtsensor. |
| Tidsplan | Eksempel: nattilstand kl. 22.00, Smart-tilstand kl. 07.00. Ret tiderne i de to inject-noder. |
| Filtervedligeholdelse | Én notifikation, når en enheds filtervedligeholdelse bliver nødvendig. |
| Offline | En notifikation, når en enhed eller bridgen går offline, og når den er tilbage. |
| NeuraCell-X&reg; | Status for radonbeskyttelse og dugpunktsstyring, med en advarsel, når en af dem starter. |

## MQTT-topics, som flowet bruger

| Topic | Retning | Indhold |
|---|---|---|
| `ambientika/<serial>/state` | ind | alle værdier for en enhed (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | ind | `online` / `offline` |
| `ambientika/neuracell/state` | ind | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | ud | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | ud | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | ud | `Dry`, `Normal`, `Moist` |

Alle topics, værdier og indstillinger: [hovedvejledningen](../../README.md#mqtt-topics) (på engelsk)

## Notifikationer på telefonen

Notifikationerne ender i en debug-node. Forbind deres udgang med en node til Telegram, Pushover eller e-mail (for eksempel `node-red-contrib-telegrambot`) for at få dem på telefonen.

## Med eller uden cloud

Ambientika MQTT Bridge læser og styrer enhederne via Ambientika-clouden og kræver derfor internet.

Til avancerede brugere, der vil være uafhængige af vores servere: flowet virker uændret med [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) i lokal tilstand (`HA_DISCOVERY_PROFILE=addon`). Enhederne kommunikerer så direkte med din hjemmeserver, helt uden cloud.

## Licens

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; er et registreret varemærke tilhørende S&uuml;dwind / Ambientika. Patentanmeldt.*
