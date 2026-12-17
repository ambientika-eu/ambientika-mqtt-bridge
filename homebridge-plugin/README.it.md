🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · **IT** · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — l'AI Neural Control System in attesa di brevetto (protezione attiva dal radon e controllo della ventilazione in base al punto di rugiada).

# homebridge-ambientika

**Apple Home per le unità di ventilazione Ambientika**

Questo plugin per [Homebridge](https://homebridge.io) porta Ambientika SMART e OFFICE nell'app Casa di Apple. Funziona insieme alla [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): la bridge legge e comanda le unità, il plugin le mostra in HomeKit.

## Che cosa compare nell'app Casa

Ogni unità del tuo account Ambientika compare da sola, come purificatore d'aria con il nome della stanza:

| Nell'app Casa | Funzione |
|---|---|
| Acceso / Spento | Spento è la modalità Off. Acceso torna all'ultima modalità, a Smart se non ce n'è una. |
| Automatico / Manuale | Automatico è la modalità SMART: l'unità si regola da sola con i propri sensori. Manuale è il recupero di calore alla velocità scelta. |
| Velocità del ventilatore | Bassa, media, alta (33 / 66 / 100 %). Scegliendo una velocità si passa al recupero di calore manuale, perché in modalità SMART l'unità sceglie la velocità da sola. |
| Umidità, temperatura, qualità dell'aria | I valori dei sensori dell'unità. |
| Filtro | Indica quando è necessaria la manutenzione dei filtri. |
| NeuraCell-X® | Un accessorio a parte con due sensori: protezione dal radon attiva, ventilazione in pausa per il controllo del punto di rugiada. |

**Unità accoppiate:** uno Slave funziona con il Master della sua zona. Ciò che imposti sul riquadro di uno Slave viene inviato al suo Master.

**Nessuna risposta:** compare finché un'unità o la bridge è offline, al posto di valori non più validi.

## Requisiti

1. Le unità sono **configurate nell'app Ambientika** e lì funzionano.
2. [Homebridge](https://homebridge.io) 1.6 o successivo, anche 2.x.
3. La [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) e un broker MQTT sono in funzione.

## Installazione

1. Apri l'interfaccia di Homebridge e vai su **Plugins**.
2. Cerca **homebridge-ambientika** e installalo.
3. Nelle impostazioni del plugin inserisci l'indirizzo del broker MQTT, con nome utente e password se il broker li richiede.
4. Riavvia Homebridge. Le unità compaiono nell'app Casa.

Senza interfaccia: installa il plugin con npm e aggiungi la piattaforma a `config.json`:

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

| Opzione | Predefinito | Significato |
|---|---|---|
| `mqttHost` | `localhost` | Nome host o indirizzo IP del broker MQTT |
| `mqttPort` | `1883` | Porta del broker MQTT |
| `mqttUsername`, `mqttPassword` | | Credenziali del broker MQTT; vuoto se consente l'accesso senza |
| `topicPrefix` | `ambientika` | Prefisso dei topic della bridge; modificarlo solo se è stato cambiato lì |
| `discoveryPrefix` | `homeassistant` | Da qui il plugin legge i nomi delle stanze delle nuove unità (prefisso discovery della bridge) |

## Siri

Siri capisce i comandi abituali, per esempio:

- «Ehi Siri, spegni la ventilazione.»
- «Ehi Siri, quanta umidità c'è in camera da letto?»

## Google Home e Amazon Alexa

Per Google Home e Amazon Alexa usate [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): lì sono disponibili il ventilatore con le sue velocità e i sensori. Le estensioni Homebridge per Google e Alexa trasmettono solo una parte di un purificatore d'aria: `homebridge-alexa` acceso/spento e la temperatura, `homebridge-gsh` la temperatura e l'umidità.

## Con o senza cloud

La Ambientika MQTT Bridge legge e comanda le unità tramite il cloud Ambientika e ha quindi bisogno di internet.

Per gli utenti avanzati che vogliono essere indipendenti dai nostri server: il plugin funziona senza modifiche con la [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in modalità locale (`HA_DISCOVERY_PROFILE=addon`). Le unità comunicano allora direttamente con il tuo server domestico, interamente senza cloud. In modalità locale, per una zona accoppiata usa il riquadro del Master.

## Risoluzione dei problemi

| Problema | Soluzione |
|---|---|
| Non compare nessuna unità | Controlla indirizzo e credenziali del broker MQTT nelle impostazioni del plugin e che la bridge sia in funzione. Nel log di Homebridge compare `Connected to MQTT broker`. |
| Un'unità mostra «Nessuna risposta» | L'unità o la bridge è offline. Controlla l'unità nell'app Ambientika e il log della bridge. |
| Un'unità si chiama `Ambientika <serial>` | Il nome della stanza non era disponibile quando l'unità è stata aggiunta. Rinominala nell'app Casa. |

## Licenza

MIT

*NeuraCell-X&reg; è un marchio registrato di S&uuml;dwind / Ambientika. In attesa di brevetto.*
