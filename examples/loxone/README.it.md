🌐 [EN](README.md) · [DE](README.de.md) · **IT** · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; l'AI Neural Control System in attesa di brevetto (protezione attiva dal radon e controllo della ventilazione in base al punto di rugiada).

# Ambientika – Guida per Loxone

Questa guida spiega come collegare Ambientika SMART e OFFICE a un **Miniserver Loxone** con la [Ambientika MQTT Bridge](../../README.md) e il plugin MQTT di Loxone Config.

## La via rapida: modelli pronti

L'[Ambientika Gateway](../../gateway/README.md) genera i modelli per Loxone Config per le vostre unità: ingressi virtuali HTTP per tutti i valori e uscite virtuali per tutti i comandi, con l'indirizzo già inserito. Importate due file per unità. Funziona con ogni Miniserver, anche senza il plugin MQTT e senza il suo limite di 16 subscription.

Avviatelo con `docker compose --profile gateway up -d --build`, aprite `http://<server>:8099` e scaricate lì i modelli. Il resto di questa guida descrive la configurazione manuale con il plugin MQTT.

## Struttura

```
Unità Ambientika (Wi-Fi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / server domestico, sempre acceso)
        |
        v
MQTT broker             (p. es. Mosquitto, può girare sullo stesso computer)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

La bridge legge e comanda le unità tramite il cloud Ambientika e ha quindi bisogno di internet. Non servono cavi verso le unità. Funziona anche interamente senza cloud, vedi [Senza cloud](#local).

## Requisiti

1. Le unità sono **configurate nell'app Ambientika** e lì funzionano.
2. La **Ambientika MQTT Bridge** e un **broker MQTT** sono in funzione, vedi "Quick Start" nella [guida principale](../../README.md). Il file compose avvia entrambi.
3. Un **Miniserver Loxone che supporta il plugin MQTT**. Il Miniserver Gen. 1 non lo supporta, vedi la [documentazione Loxone](https://www.loxone.com/itit/kb/mqtt/).
4. Una versione di **Loxone Config** che contiene il plugin MQTT.

Il plugin si collega a un solo broker e consente **16 subscription e 16 publish** per Miniserver. Basta una subscription per unità, perché tutti i valori arrivano in un unico messaggio.

### Numero di serie

In tutti i topic sostituire `<serial>` con il numero di serie dell'unità. All'avvio la bridge scrive i numeri di serie nel log (`docker compose logs ambientika-bridge`). `ambientika` è il prefisso predefinito (`MQTT_TOPIC_PREFIX`).

### Unità accoppiate

Le unità di una zona funzionano insieme al loro **Master**. Per ogni zona usare la subscription del Master e inviare i comandi solo al Master; gli Slave seguono.

---

## Passo 1: aggiungere il plugin MQTT

1. Aprire **Loxone Config** e collegarsi al Miniserver.
2. Aggiungere il plugin **MQTT** tra le periferiche di rete (**Network Periphery**).
3. Inserire le impostazioni:

| Impostazione | Valore |
|---------|-------|
| Broker address | indirizzo IP del broker MQTT, p. es. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | un nome non usato da nessun altro client MQTT, p. es. `loxone-miniserver` |
| Username / Password | come impostato nel broker; vuoto se consente l'accesso anonimo |

4. Salvare nel Miniserver e controllare l'**Onlinestatus** del plugin.

---

## Passo 2: ricevere i valori

Creare sotto il plugin una **Subscription** per ogni unità (per una zona: il Master):

| Oggetto | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Fornisce un testo come questo (abbreviato):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Numeri: blocco Command Recognition

Collegare la subscription all'ingresso di testo **T** di un blocco **Command Recognition** (riconoscimento comandi), un blocco per ogni valore. Inserire nelle proprietà questo modello:

| Valore | Command Recognition | Risultato |
|-------|---------------------|--------|
| Temperatura | `\i"temperature": \i\v` | °C |
| Umidità | `\i"humidity": \i\v` | % |
| Modalità di funzionamento | `\i"operating_mode_num": \i\v` | 0 - 11, vedi la tabella al passo 3 |
| Velocità del ventilatore | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Qualità dell'aria | `\i"air_quality_num": \i\v` | 4 = molto buona, 3 = buona, 2 = media, 1 = scarsa, 0 = cattiva |
| Filtro | `\i"filter_status_num": \i\v` | 0 = buono, 1 = medio, 2 = sporco (manutenzione del filtro necessaria) |

Mantenere esattamente le virgolette, i due punti e lo spazio che segue.

Un campo è `null` finché non esiste un numero, per esempio `fan_speed_num` mentre l'unità funziona alla propria velocità notturna.

### 2.2 - Valori sì/no: blocco Status

Command Recognition legge numeri, non `true` e `false`. Collegare in questo caso la subscription a un ingresso del blocco **Status** e usare l'operatore `*=` (contiene):

| Condizione | Valore di stato |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| altrimenti | 0 |

L'uscita **Val** vale 1 finché l'allarme umidità è attivo. Funziona con qualsiasi testo del messaggio, p. es. `"fan_speed": "Night"`.

### 2.3 - La bridge è in funzione? (facoltativo)

| Oggetto | Topic | Testo |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Valutare il testo con un blocco Status (I1 `==` `online`).

---

## Passo 3: inviare comandi

Creare sotto il plugin un **Publish** per ogni comando:

| Comando | Topic | Testi ammessi |
|--------|-------|----------------|
| Modalità di funzionamento | `ambientika/<serial>/set/operating_mode` | vedi la tabella sotto |
| Velocità del ventilatore | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Soglia di umidità | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Sensore crepuscolare | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Reset filtro | `ambientika/<serial>/set/reset_filter` | qualsiasi testo, p. es. `1` |

Il testo viene inviato così com'è, senza virgolette. Rispettare maiuscole e minuscole.

In `Smart` e `Auto` l'unità sceglie da sola la velocità. Per impostare la velocità da Loxone usarla insieme a `ManualHeatRecovery`.

### Modalità di funzionamento

| `operating_mode_num` | Testo da inviare | Significato |
|---|---|---|
| 0 | `Smart` | Modalità SMART, l'unità si regola da sola con i propri sensori (consigliata) |
| 1 | `Auto` | Automatico |
| 2 | `ManualHeatRecovery` | Recupero di calore alla velocità scelta |
| 3 | `Night` | Modalità notte |
| 4 | `AwayHome` | Fuori casa |
| 5 | `Surveillance` | Sorveglianza |
| 6 | `TimedExpulsion` | Espulsione per 20 minuti, poi ritorno alla modalità precedente |
| 7 | `Expulsion` | Espulsione continua |
| 8 | `Intake` | Immissione continua |
| 9 | `MasterSlaveFlow` | Flusso d'aria costante dal Master allo Slave |
| 10 | `SlaveMasterFlow` | Flusso d'aria costante dallo Slave al Master |
| 11 | `Off` | Spento |

### Dal numero al testo: blocco Status

I blocchi Loxone lavorano di solito con numeri, la bridge si aspetta un testo. Il blocco **Status** traduce: collegare la sua uscita di testo **Txt** al Publish. Esempio con un blocco **Radio Buttons** per l'app:

| Condizione | Testo di stato |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Più valori in un comando

Modalità e velocità si possono inviare anche insieme, come oggetto JSON al topic `ambientika/<serial>/set`. Basta un solo Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Passo 4: esempi

In modalità SMART le unità si regolano da sole. Loxone è più utile per ciò che le unità non possono sapere.

**Espulsione in bagno premendo un pulsante**

    [Pulsante] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

L'unità espelle aria per 20 minuti e poi torna da sola alla modalità precedente.

**Notte e giorno**

    [Notte] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Giorno] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Manutenzione del filtro come notifica**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Notifica]

Non ricollegare direttamente i valori ricevuti a un Publish della stessa unità, altrimenti Loxone sovrascrive le modifiche fatte dall'app o dal telecomando.

---

<a id="local"></a>
## Senza cloud (per utenti avanzati)

Tutto ciò che è descritto in questa guida funziona anche **interamente senza il cloud Ambientika**, in modo indipendente dai nostri server: con la [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in modalità locale. Le unità comunicano allora direttamente con il server domestico.

1. Configurare una volta le unità nell'app Ambientika, con zone, Master e Slave.
2. Nella cartella della Local App creare il file `.env` da `env.local.example.txt` e aggiungere questa riga: `HA_DISCOVERY_PROFILE=addon`
3. Fermare la MQTT Bridge e avviare al suo posto la Local App in modalità locale: `docker compose -f docker-compose.local.yml up -d --build`
4. Reindirizzare le unità al server domestico, come descritto qui: [Modalità locale senza server](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.it.md)

La bridge locale usa allora gli stessi topic, valori e comandi di questa guida. Ci sono tre differenze:

- Inviare modalità e velocità separatamente; il comando JSON combinato non è disponibile.
- Lo stato di NeuraCell-X&reg; si trova su questo topic, senza il campo `override_active`: `ambientika/neuracell/addon_state`
- Le unità non ricevono dati meteo dal server.

---

## NeuraCell-X&reg;

Con un misuratore di radon Ambientika o con il controllo del punto di rugiada (Taupunktsteuerung), NeuraCell-X&reg; (in attesa di brevetto) pubblica il proprio stato in JSON. Creare una **Subscription** con il topic `ambientika/neuracell/state`:

| Valore | Blocco | Modello o condizione |
|-------|-------|----------------------|
| Protezione dal radon attiva | Status | I1 `*=` `"radon_protection": true` |
| Ventilazione in pausa, aria troppo umida | Status | I1 `*=` `"dewpoint_block": true` |
| Una protezione qualsiasi attiva | Status | I1 `*=` `"override_active": true` |
| Valore di radon in Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Punto di rugiada interno in °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Punto di rugiada esterno in °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Quando la protezione dal radon è attiva, NeuraCell-X&reg; regola i ventilatori in modo da creare nel locale una zona di sovrapressione. Le modalità inviate in questo periodo vengono applicate al termine della protezione (l'espulsione di 20 minuti non viene recuperata).

*NeuraCell-X&reg; è un marchio registrato di S&uuml;dwind / Ambientika. In attesa di brevetto.*

---

## Buono a sapersi

- **Ritardo:** la bridge legge le unità ogni 30 secondi (`POLL_INTERVAL`) e Loxone valuta una subscription al massimo ogni 2 secondi. Una modifica fatta nell'app compare quindi in Loxone dopo breve tempo.
- **Comandi senza retain:** il broker consegnerebbe di nuovo un comando memorizzato a ogni avvio della bridge. Lasciare *retain* disattivato per i topic sotto `/set`.
- **I nomi in Loxone Config** possono variare leggermente secondo versione e lingua.

## Risoluzione dei problemi

| Problema | Soluzione |
|---------|----------|
| Il plugin non è online | Controllare indirizzo IP, porta, nome utente e password del broker; il Client ID deve essere unico |
| La subscription resta vuota | Confrontare il numero di serie nel topic con il log della bridge; verificare che la bridge sia in funzione |
| Il testo arriva, ma Command Recognition mostra 0 | Confrontare il modello con la tabella, compreso lo spazio dopo i due punti |
| Un comando non ha effetto | Nel log della bridge compare `Command received` con il testo arrivato. Se la riga manca, controllare il topic; se segue `Invalid value`, controllare l'ortografia |
| Un'unità accoppiata non segue | Inviare il comando al Master della zona |

Per vedere che cosa pubblica la bridge, indipendentemente da Loxone:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Tutti i topic, i valori e le impostazioni: [guida principale](../../README.md#mqtt-topics) (in inglese)
