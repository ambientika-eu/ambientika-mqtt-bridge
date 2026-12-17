🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · **SV** · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; det patentsökta AI Neural Control System (aktivt radonskydd och daggpunktsstyrd ventilation).

# Ambientika – Node-RED-flöde

Den här mappen innehåller ett Node-RED-flöde att importera. Det visar värdena från dina Ambientika-aggregat och styr dem via [Ambientika MQTT Bridge](../../README.md).

## Förutsättningar

1. Aggregaten är **konfigurerade i Ambientika-appen** och fungerar där.
2. **Ambientika MQTT Bridge** och en **MQTT-broker** är igång, se ”Quick Start” i [huvudguiden](../../README.md). Compose-filen startar båda.
3. **Node-RED** är installerat (fristående, som tillägg i Home Assistant eller på en Raspberry Pi).

## Importera flödet

1. Öppna Node-RED i webbläsaren (oftast `http://localhost:1880`).
2. Menyn uppe till höger → **Import**.
3. Välj filen [`ambientika-flow.json`](ambientika-flow.json) eller klistra in dess innehåll.
4. Dubbelklicka på noden **Local MQTT Broker** och ange adressen till din broker, med inloggning om den har en.
5. Klicka på **Deploy**.

## Det här innehåller flödet

| Del | Funktion |
|---|---|
| Aggregatens värden | Läser `ambientika/+/state` och visar läge, fläktsteg, temperatur, luftfuktighet, luftkvalitet och filter för varje aggregat i felsökningspanelen. |
| Vilket aggregat knapparna styr | Den första Master som rapporterar. För ett annat aggregat anger du dess serienummer i noden **Use this unit** och trycker på dess knapp. Välj Master för en kopplad zon. |
| Driftläge | Knappar för Smart (rekommenderas), Auto, Natt, frånluft i 20 minuter och Av. |
| Fläktsteg | Low, Medium, High. Skickas tillsammans med manuell värmeåtervinning, eftersom aggregatet i Smart och Auto själv väljer fläktsteg. |
| Fukttröskel | Dry, Normal, Moist: tröskeln för aggregatets fuktsensor. |
| Tidsschema | Exempel: nattläge kl. 22.00, Smart-läge kl. 07.00. Ändra tiderna i de två inject-noderna. |
| Filterunderhåll | En avisering när filterunderhåll behövs för ett aggregat. |
| Offline | En avisering när ett aggregat eller bryggan går offline, och när det är tillbaka. |
| NeuraCell-X&reg; | Status för radonskydd och daggpunktsstyrning, med ett larm när något av dem startar. |

## MQTT-topics som flödet använder

| Topic | Riktning | Innehåll |
|---|---|---|
| `ambientika/<serial>/state` | in | alla värden för ett aggregat (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | in | `online` / `offline` |
| `ambientika/neuracell/state` | in | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | ut | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | ut | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | ut | `Dry`, `Normal`, `Moist` |

Alla topics, värden och inställningar: [huvudguiden](../../README.md#mqtt-topics) (på engelska)

## Aviseringar i telefonen

Aviseringarna slutar i en debug-nod. Koppla deras utgång till en nod för Telegram, Pushover eller e-post (till exempel `node-red-contrib-telegrambot`) för att få dem i telefonen.

## Med eller utan moln

Ambientika MQTT Bridge läser och styr aggregaten via Ambientikas moln och behöver därför internet.

För avancerade användare som vill vara oberoende av våra servrar: flödet fungerar oförändrat med [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) i lokalt läge (`HA_DISCOVERY_PROFILE=addon`). Aggregaten kommunicerar då direkt med din hemserver, helt utan moln.

## Licens

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; är ett registrerat varumärke som tillhör S&uuml;dwind / Ambientika. Patentsökt.*
