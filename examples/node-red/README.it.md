🌐 [EN](README.md) · [DE](README.de.md) · **IT** · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; l'AI Neural Control System in attesa di brevetto (protezione attiva dal radon e controllo della ventilazione in base al punto di rugiada).

# Ambientika – Flow per Node-RED

Questa cartella contiene un flow Node-RED da importare. Mostra i valori delle tue unità Ambientika e le comanda tramite la [Ambientika MQTT Bridge](../../README.md).

## Requisiti

1. Le unità sono **configurate nell'app Ambientika** e lì funzionano.
2. La **Ambientika MQTT Bridge** e un **broker MQTT** sono in funzione, vedi "Quick Start" nella [guida principale](../../README.md). Il file compose avvia entrambi.
3. **Node-RED** è installato (da solo, come add-on di Home Assistant o su un Raspberry Pi).

## Importare il flow

1. Apri Node-RED nel browser (di solito `http://localhost:1880`).
2. Menu in alto a destra → **Import**.
3. Scegli il file [`ambientika-flow.json`](ambientika-flow.json) o incollane il contenuto.
4. Fai doppio clic sul nodo **Local MQTT Broker** e inserisci l'indirizzo del tuo broker, con le credenziali se le richiede.
5. Fai clic su **Deploy**.

## Che cosa contiene il flow

| Parte | Funzione |
|---|---|
| Valori delle unità | Legge `ambientika/+/state` e mostra modalità, velocità, temperatura, umidità, qualità dell'aria e filtro di ogni unità nella barra laterale di debug. |
| Quale unità comandano i pulsanti | Il primo Master che si presenta. Per scegliere un'altra unità, inserisci il suo numero di serie nel nodo **Use this unit** e premi il suo pulsante. Per una zona accoppiata scegli il Master. |
| Modalità di funzionamento | Pulsanti per Smart (consigliata), Auto, Notte, espulsione per 20 minuti e Spento. |
| Velocità del ventilatore | Low, Medium, High. Inviata insieme al recupero di calore manuale, perché in Smart e Auto l'unità sceglie la velocità da sola. |
| Soglia di umidità | Dry, Normal, Moist: la soglia del sensore di umidità dell'unità. |
| Programmazione oraria | Esempio: modalità notte alle 22:00, modalità Smart alle 07:00. Cambia gli orari nei due nodi inject. |
| Manutenzione dei filtri | Una notifica quando la manutenzione dei filtri di un'unità diventa necessaria. |
| Offline | Una notifica quando un'unità o la bridge va offline, e quando torna online. |
| NeuraCell-X&reg; | Stato della protezione dal radon e del controllo del punto di rugiada, con un avviso quando una delle due si attiva. |

## Topic MQTT usati dal flow

| Topic | Direzione | Contenuto |
|---|---|---|
| `ambientika/<serial>/state` | ingresso | tutti i valori di un'unità (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | ingresso | `online` / `offline` |
| `ambientika/neuracell/state` | ingresso | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | uscita | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | uscita | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | uscita | `Dry`, `Normal`, `Moist` |

Tutti i topic, i valori e le impostazioni: [guida principale](../../README.md#mqtt-topics) (in inglese)

## Notifiche sul telefono

Le notifiche terminano in un nodo di debug. Collega la loro uscita a un nodo per Telegram, Pushover o e-mail (per esempio `node-red-contrib-telegrambot`) per riceverle sul telefono.

## Con o senza cloud

La Ambientika MQTT Bridge legge e comanda le unità tramite il cloud Ambientika e ha quindi bisogno di internet.

Per gli utenti avanzati che vogliono essere indipendenti dai nostri server: il flow funziona senza modifiche con la [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in modalità locale (`HA_DISCOVERY_PROFILE=addon`). Le unità comunicano allora direttamente con il tuo server domestico, interamente senza cloud.

## Licenza

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; è un marchio registrato di S&uuml;dwind / Ambientika. In attesa di brevetto.*
