🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · **SV** · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; det patentsökta AI Neural Control System (aktivt radonskydd och daggpunktsstyrd ventilation).

# Ambientika – Guide för Loxone

Den här guiden visar hur du ansluter Ambientika SMART och OFFICE till en **Loxone Miniserver** med [Ambientika MQTT Bridge](../../README.md) och MQTT-pluginet i Loxone Config.

## Den snabba vägen: färdiga mallar

[Ambientika Gateway](../../gateway/README.md) skapar mallarna för Loxone Config för dina aggregat: virtuella HTTP-ingångar för alla värden och virtuella utgångar för alla kommandon, med adressen redan ifylld. Du importerar två filer per aggregat. Det fungerar med alla Miniserver, även utan MQTT-pluginet och utan dess gräns på 16 prenumerationer.

Starta den med `docker compose --profile gateway up -d --build`, öppna `http://<server>:8099` och ladda ner mallarna där. Resten av den här guiden beskriver den manuella vägen med MQTT-pluginet.

## Uppbyggnad

```
Ambientika-aggregat (wifi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / hemserver, alltid på)
        |
        v
MQTT broker             (t.ex. Mosquitto, kan köras på samma dator)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

Bryggan läser och styr aggregaten via Ambientikas moln och behöver därför internet. Inga kablar till aggregaten behövs. Det fungerar även helt utan moln, se [Utan moln](#local).

## Förutsättningar

1. Aggregaten är **konfigurerade i Ambientika-appen** och fungerar där.
2. **Ambientika MQTT Bridge** och en **MQTT-broker** är igång, se ”Quick Start” i [huvudguiden](../../README.md). Compose-filen startar båda.
3. En **Loxone Miniserver som stöder MQTT-pluginet**. Miniserver Gen. 1 gör det inte, se [Loxones dokumentation](https://www.loxone.com/enen/kb/mqtt/).
4. En version av **Loxone Config** som innehåller MQTT-pluginet.

Pluginet ansluter till en broker och tillåter **16 subscriptions och 16 publishes** per Miniserver. En subscription per aggregat räcker, eftersom alla värden kommer i ett meddelande.

### Serienummer

Ersätt `<serial>` i alla topics med aggregatets serienummer. Bryggan skriver serienumren i loggen vid start (`docker compose logs ambientika-bridge`). `ambientika` är standardprefixet (`MQTT_TOPIC_PREFIX`).

### Kopplade aggregat

Aggregaten i en zon arbetar tillsammans med sin **Master**. Prenumerera på Master i varje zon och skicka kommandon endast till Master; Slave-aggregaten följer med.

---

## Steg 1: lägg till MQTT-pluginet

1. Öppna **Loxone Config** och anslut till din Miniserver.
2. Lägg till pluginet **MQTT** under nätverksenheterna (**Network Periphery**).
3. Ange inställningarna:

| Inställning | Värde |
|---------|-------|
| Broker address | IP-adressen till din MQTT-broker, t.ex. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | ett namn som ingen annan MQTT-klient använder, t.ex. `loxone-miniserver` |
| Username / Password | enligt inställningen i brokern; tomt om den tillåter anonym åtkomst |

4. Spara till Miniservern och kontrollera pluginets **Onlinestatus**.

---

## Steg 2: ta emot värden

Skapa en **Subscription** under pluginet för varje aggregat (för en zon: Master):

| Objekt | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Den levererar en text som denna (förkortad):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Tal: blocket Command Recognition

Koppla din subscription till textingången **T** på ett **Command Recognition**-block (kommandoigenkänning), ett block per värde. Ange detta mönster i egenskaperna:

| Värde | Command Recognition | Resultat |
|-------|---------------------|--------|
| Temperatur | `\i"temperature": \i\v` | °C |
| Luftfuktighet | `\i"humidity": \i\v` | % |
| Driftläge | `\i"operating_mode_num": \i\v` | 0 - 11, se tabellen i steg 3 |
| Fläktsteg | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Luftkvalitet | `\i"air_quality_num": \i\v` | 4 = mycket bra, 3 = bra, 2 = medel, 1 = mindre bra, 0 = dålig |
| Filter | `\i"filter_status_num": \i\v` | 0 = bra, 1 = medel, 2 = smutsigt (filterunderhåll krävs) |

Behåll citattecknen, kolonet och mellanslaget efter det exakt som det visas.

Ett fält är `null` så länge det inte finns något tal, till exempel `fan_speed_num` när aggregatet går på sitt eget nattsteg.

### 2.2 - Ja/nej-värden: blocket Status

Command Recognition läser tal, inte `true` och `false`. Koppla då i stället din subscription till en ingång på blocket **Status** och använd operatorn `*=` (innehåller):

| Villkor | Statusvärde |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| annars | 0 |

Utgången **Val** är då 1 så länge fuktlarmet är aktivt. Det fungerar med alla texter i meddelandet, t.ex. `"fan_speed": "Night"`.

### 2.3 - Är bryggan igång? (valfritt)

| Objekt | Topic | Text |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Utvärdera texten med ett Status-block (I1 `==` `online`).

---

## Steg 3: skicka kommandon

Skapa en **Publish** under pluginet för varje kommando:

| Kommando | Topic | Tillåtna texter |
|--------|-------|----------------|
| Driftläge | `ambientika/<serial>/set/operating_mode` | se tabellen nedan |
| Fläktsteg | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Fukttröskel | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Skymningssensor | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Filteråterställning | `ambientika/<serial>/set/reset_filter` | valfri text, t.ex. `1` |

Texten skickas som den är, utan citattecken. Skilj på stora och små bokstäver.

I `Smart` och `Auto` väljer aggregatet själv fläktsteg. Använd fläktsteget tillsammans med `ManualHeatRecovery` för att ställa in det från Loxone.

### Driftlägen

| `operating_mode_num` | Text att skicka | Betydelse |
|---|---|---|
| 0 | `Smart` | SMART-läge, aggregatet reglerar sig självt med sina sensorer (rekommenderas) |
| 1 | `Auto` | Automatik |
| 2 | `ManualHeatRecovery` | Värmeåtervinning med valt fläktsteg |
| 3 | `Night` | Nattläge |
| 4 | `AwayHome` | Bortaläge |
| 5 | `Surveillance` | Övervakning |
| 6 | `TimedExpulsion` | Frånluft i 20 minuter, sedan tillbaka till föregående läge |
| 7 | `Expulsion` | Kontinuerlig frånluft |
| 8 | `Intake` | Kontinuerlig tilluft |
| 9 | `MasterSlaveFlow` | Konstant luftflöde från Master till Slave |
| 10 | `SlaveMasterFlow` | Konstant luftflöde från Slave till Master |
| 11 | `Off` | Av |

### Från tal till text: blocket Status

Loxone-block arbetar oftast med tal, men bryggan förväntar sig en text. Blocket **Status** översätter: koppla dess textutgång **Txt** till Publish. Exempel med ett **Radio Buttons**-block för appen:

| Villkor | Statustext |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Flera värden i ett kommando

Läge och fläktsteg kan även skickas tillsammans, som ett JSON-objekt till topic `ambientika/<serial>/set`. Då räcker en enda Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Steg 4: exempel

I SMART-läge reglerar aggregaten sig själva. Loxone gör störst nytta för sådant som aggregaten inte kan veta.

**Frånluft i badrummet med en knapptryckning**

    [Tryckknapp] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

Aggregatet suger ut luft i 20 minuter och går sedan själv tillbaka till föregående läge.

**Natt och dag**

    [Natt] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Dag] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Filterunderhåll som avisering**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Avisering]

Koppla inte mottagna värden direkt tillbaka till en Publish för samma aggregat, annars skriver Loxone över ändringar som gjorts i appen eller med fjärrkontrollen.

---

<a id="local"></a>
## Utan moln (för avancerade användare)

Allt i den här guiden fungerar även **helt utan Ambientikas moln**, oberoende av våra servrar: med [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) i lokalt läge. Aggregaten kommunicerar då direkt med din hemserver.

1. Konfigurera aggregaten en gång i Ambientika-appen, med zoner, Master och Slave.
2. Skapa filen `.env` från `env.local.example.txt` i mappen för Local App och lägg till denna rad: `HA_DISCOVERY_PROFILE=addon`
3. Stoppa MQTT Bridge och starta i stället Local App i lokalt läge: `docker compose -f docker-compose.local.yml up -d --build`
4. Dirigera om aggregaten till din hemserver enligt beskrivningen här: [Lokalt läge utan server](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.sv.md)

Den lokala bryggan använder då samma topics, värden och kommandon som i den här guiden. Det finns tre skillnader:

- Skicka läge och fläktsteg var för sig; det kombinerade JSON-kommandot finns inte.
- Statusen för NeuraCell-X&reg; finns på denna topic, utan fältet `override_active`: `ambientika/neuracell/addon_state`
- Aggregaten får inga väderdata från servern.

---

## NeuraCell-X&reg;

Med en radonmätare från Ambientika eller daggpunktsstyrningen (Taupunktsteuerung) publicerar NeuraCell-X&reg; (patentsökt) sin status som JSON. Skapa en **Subscription** med topic `ambientika/neuracell/state`:

| Värde | Block | Mönster eller villkor |
|-------|-------|----------------------|
| Radonskydd aktivt | Status | I1 `*=` `"radon_protection": true` |
| Ventilationen pausad, luften för fuktig | Status | I1 `*=` `"dewpoint_block": true` |
| Något skydd aktivt | Status | I1 `*=` `"override_active": true` |
| Radonhalt i Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Daggpunkt inne i °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Daggpunkt ute i °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

När radonskyddet är aktivt styr NeuraCell-X&reg; fläktarna så att det bildas en övertryckszon i rummet. Lägen som skickas under tiden tillämpas när skyddet upphör (20 minuters frånluft tas inte igen).

*NeuraCell-X&reg; är ett registrerat varumärke som tillhör S&uuml;dwind / Ambientika. Patentsökt.*

---

## Bra att veta

- **Fördröjning:** bryggan läser aggregaten var 30:e sekund (`POLL_INTERVAL`) och Loxone utvärderar en subscription högst varannan sekund. En ändring i appen syns därför i Loxone efter en kort stund.
- **Kommandon utan retain:** brokern skulle leverera ett sparat kommando på nytt vid varje start av bryggan. Låt *retain* vara avstängt för topics under `/set`.
- **Namnen i Loxone Config** kan skilja sig något mellan versioner och språk.

## Felsökning

| Problem | Lösning |
|---------|----------|
| Pluginet är inte online | Kontrollera brokerns IP-adress, port, användarnamn och lösenord; Client ID får bara förekomma en gång |
| Din subscription förblir tom | Jämför serienumret i topic med bryggans logg; kontrollera att bryggan är igång |
| Texten kommer fram, men Command Recognition visar 0 | Jämför mönstret med tabellen, även mellanslaget efter kolonet |
| Ett kommando har ingen effekt | I bryggans logg står `Command received` med den mottagna texten. Saknas raden, kontrollera topic; följs den av `Invalid value`, kontrollera stavningen |
| Ett kopplat aggregat följer inte med | Skicka kommandot till zonens Master |

Så ser du vad bryggan publicerar, oberoende av Loxone:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Alla topics, värden och inställningar: [huvudguiden](../../README.md#mqtt-topics) (på engelska)
