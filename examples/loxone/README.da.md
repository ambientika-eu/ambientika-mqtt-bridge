🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · **DA** · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; det patentanmeldte AI Neural Control System (aktiv radonbeskyttelse og dugpunktsstyret ventilation).

# Ambientika – Vejledning til Loxone

Denne vejledning viser, hvordan du forbinder Ambientika SMART og OFFICE med en **Loxone Miniserver** via [Ambientika MQTT Bridge](../../README.md) og MQTT-pluginet i Loxone Config.

## Den hurtige vej: færdige skabeloner

[Ambientika Gateway](../../gateway/README.md) laver skabelonerne til Loxone Config til dine enheder: virtuelle HTTP-indgange til alle værdier og virtuelle udgange til alle kommandoer, med adressen allerede udfyldt. Du importerer to filer pr. enhed. Det virker med enhver Miniserver, også uden MQTT-pluginet og uden dets grænse på 16 abonnementer.

Start den med `docker compose --profile gateway up -d --build`, åbn `http://<server>:8099`, og hent skabelonerne dér. Resten af denne vejledning beskriver den manuelle vej med MQTT-pluginet.

## Opbygning

```
Ambientika-enheder (wi-fi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / hjemmeserver, altid tændt)
        |
        v
MQTT broker             (f.eks. Mosquitto, kan køre på samme computer)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

Bridgen læser og styrer enhederne via Ambientika-clouden og kræver derfor internet. Der skal ikke bruges kabler til enhederne. Det virker også helt uden cloud, se [Uden cloud](#local).

## Forudsætninger

1. Enhederne er **sat op i Ambientika-appen** og virker der.
2. **Ambientika MQTT Bridge** og en **MQTT-broker** kører, se "Quick Start" i [hovedvejledningen](../../README.md). Compose-filen starter begge dele.
3. En **Loxone Miniserver, der understøtter MQTT-pluginet**. Det gør Miniserver Gen. 1 ikke, se [Loxones dokumentation](https://www.loxone.com/enen/kb/mqtt/).
4. En version af **Loxone Config**, der indeholder MQTT-pluginet.

Pluginet forbinder til én broker og tillader **16 subscriptions og 16 publishes** pr. Miniserver. Én subscription pr. enhed er nok, fordi alle værdier kommer i én besked.

### Serienummer

Erstat `<serial>` i alle topics med enhedens serienummer. Bridgen skriver serienumrene i loggen ved start (`docker compose logs ambientika-bridge`). `ambientika` er standardpræfikset (`MQTT_TOPIC_PREFIX`).

### Koblede enheder

Enhederne i en zone kører sammen med deres **Master**. Abonner på Master i hver zone, og send kun kommandoer til Master; Slave-enhederne følger med.

---

## Trin 1: tilføj MQTT-pluginet

1. Åbn **Loxone Config**, og opret forbindelse til din Miniserver.
2. Tilføj pluginet **MQTT** under netværksenhederne (**Network Periphery**).
3. Angiv indstillingerne:

| Indstilling | Værdi |
|---------|-------|
| Broker address | IP-adressen på din MQTT-broker, f.eks. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | et navn, som ingen anden MQTT-klient bruger, f.eks. `loxone-miniserver` |
| Username / Password | som indstillet i brokeren; tomt, hvis den tillader anonym adgang |

4. Gem i Miniserveren, og kontrollér pluginets **Onlinestatus**.

---

## Trin 2: modtag værdierne

Opret en **Subscription** under pluginet for hver enhed (for en zone: Master):

| Objekt | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Den leverer en tekst som denne (forkortet):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Tal: blokken Command Recognition

Forbind din subscription med tekstindgangen **T** på en **Command Recognition**-blok (kommandogenkendelse), én blok pr. værdi. Angiv dette mønster i egenskaberne:

| Værdi | Command Recognition | Resultat |
|-------|---------------------|--------|
| Temperatur | `\i"temperature": \i\v` | °C |
| Luftfugtighed | `\i"humidity": \i\v` | % |
| Driftstilstand | `\i"operating_mode_num": \i\v` | 0 - 11, se tabellen i trin 3 |
| Ventilatortrin | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Luftkvalitet | `\i"air_quality_num": \i\v` | 4 = meget god, 3 = god, 2 = middel, 1 = ringe, 0 = dårlig |
| Filter | `\i"filter_status_num": \i\v` | 0 = godt, 1 = middel, 2 = snavset (filtervedligeholdelse nødvendig) |

Behold anførselstegnene, kolonet og mellemrummet efter det præcis som vist.

Et felt er `null`, så længe der ikke er et tal, f.eks. `fan_speed_num`, mens enheden kører på sit eget nattrin.

### 2.2 - Ja/nej-værdier: blokken Status

Command Recognition læser tal, ikke `true` og `false`. Forbind i stedet din subscription med en indgang på blokken **Status**, og brug operatoren `*=` (indeholder):

| Betingelse | Statusværdi |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| ellers | 0 |

Udgangen **Val** er så 1, så længe fugtalarmen er aktiv. Det virker med alle tekster i beskeden, f.eks. `"fan_speed": "Night"`.

### 2.3 - Kører bridgen? (valgfrit)

| Objekt | Topic | Tekst |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Vurder teksten med en Status-blok (I1 `==` `online`).

---

## Trin 3: send kommandoer

Opret en **Publish** under pluginet for hver kommando:

| Kommando | Topic | Tilladte tekster |
|--------|-------|----------------|
| Driftstilstand | `ambientika/<serial>/set/operating_mode` | se tabellen nedenfor |
| Ventilatortrin | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Fugttærskel | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Skumringssensor | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Filternulstilling | `ambientika/<serial>/set/reset_filter` | vilkårlig tekst, f.eks. `1` |

Teksten sendes, som den er, uden anførselstegn. Der skelnes mellem store og små bogstaver.

I `Smart` og `Auto` vælger enheden selv ventilatortrinnet. Brug trinnet sammen med `ManualHeatRecovery` for at indstille det fra Loxone.

### Driftstilstande

| `operating_mode_num` | Tekst, der sendes | Betydning |
|---|---|---|
| 0 | `Smart` | SMART-tilstand, enheden regulerer sig selv med sine sensorer (anbefales) |
| 1 | `Auto` | Automatik |
| 2 | `ManualHeatRecovery` | Varmegenvinding på det valgte trin |
| 3 | `Night` | Nattilstand |
| 4 | `AwayHome` | Ude af huset |
| 5 | `Surveillance` | Overvågning |
| 6 | `TimedExpulsion` | Udsugning i 20 minutter, derefter tilbage til den forrige tilstand |
| 7 | `Expulsion` | Konstant udsugning |
| 8 | `Intake` | Konstant indblæsning |
| 9 | `MasterSlaveFlow` | Konstant luftstrøm fra Master til Slave |
| 10 | `SlaveMasterFlow` | Konstant luftstrøm fra Slave til Master |
| 11 | `Off` | Slukket |

### Fra tal til tekst: blokken Status

Loxone-blokke arbejder som regel med tal, men bridgen forventer en tekst. Blokken **Status** oversætter: forbind dens tekstudgang **Txt** med Publish. Eksempel med en **Radio Buttons**-blok til appen:

| Betingelse | Statustekst |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Flere værdier i én kommando

Tilstand og ventilatortrin kan også sendes sammen som et JSON-objekt til topic `ambientika/<serial>/set`. Så er én Publish nok:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Trin 4: eksempler

I SMART-tilstand regulerer enhederne sig selv. Loxone er mest nyttig til det, enhederne ikke kan vide.

**Udsugning på badeværelset med et tryk på en knap**

    [Trykknap] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

Enheden suger ud i 20 minutter og går derefter selv tilbage til den forrige tilstand.

**Nat og dag**

    [Nat] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Dag] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Filtervedligeholdelse som notifikation**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Notifikation]

Forbind ikke modtagne værdier direkte med en Publish til samme enhed, ellers overskriver Loxone ændringer foretaget i appen eller med fjernbetjeningen.

---

<a id="local"></a>
## Uden cloud (for avancerede brugere)

Alt i denne vejledning virker også **helt uden Ambientika-clouden**, uafhængigt af vores servere: med [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) i lokal tilstand. Enhederne kommunikerer så direkte med din hjemmeserver.

1. Sæt enhederne op én gang i Ambientika-appen med zoner, Master og Slave.
2. Opret filen `.env` ud fra `env.local.example.txt` i mappen til Local App, og tilføj denne linje: `HA_DISCOVERY_PROFILE=addon`
3. Stop MQTT Bridge, og start i stedet Local App i lokal tilstand: `docker compose -f docker-compose.local.yml up -d --build`
4. Omdiriger enhederne til din hjemmeserver som beskrevet her: [Lokal tilstand uden server](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.da.md)

Den lokale bridge bruger så de samme topics, værdier og kommandoer som i denne vejledning. Der er tre forskelle:

- Send tilstand og ventilatortrin hver for sig; den samlede JSON-kommando findes ikke.
- Status for NeuraCell-X&reg; ligger på dette topic, uden feltet `override_active`: `ambientika/neuracell/addon_state`
- Enhederne får ingen vejrdata fra serveren.

---

## NeuraCell-X&reg;

Med en radonmåler fra Ambientika eller dugpunktsstyringen (Taupunktsteuerung) offentliggør NeuraCell-X&reg; (patentanmeldt) sin status som JSON. Opret en **Subscription** med topic `ambientika/neuracell/state`:

| Værdi | Blok | Mønster eller betingelse |
|-------|-------|----------------------|
| Radonbeskyttelse aktiv | Status | I1 `*=` `"radon_protection": true` |
| Ventilation sat på pause, luften er for fugtig | Status | I1 `*=` `"dewpoint_block": true` |
| En beskyttelse er aktiv | Status | I1 `*=` `"override_active": true` |
| Radonniveau i Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Dugpunkt inde i °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Dugpunkt ude i °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Mens radonbeskyttelsen er aktiv, styrer NeuraCell-X&reg; ventilatorerne, så der opstår en overtrykszone i rummet. Tilstande, der sendes i mellemtiden, anvendes, når beskyttelsen slutter (20 minutters udsugning bliver ikke indhentet).

*NeuraCell-X&reg; er et registreret varemærke tilhørende S&uuml;dwind / Ambientika. Patentanmeldt.*

---

## Godt at vide

- **Forsinkelse:** bridgen læser enhederne hvert 30. sekund (`POLL_INTERVAL`), og Loxone behandler en subscription højst hvert 2. sekund. En ændring i appen vises derfor i Loxone efter kort tid.
- **Kommandoer uden retain:** brokeren ville levere en gemt kommando igen, hver gang bridgen starter. Lad *retain* være slået fra for topics under `/set`.
- **Navnene i Loxone Config** kan afvige lidt mellem versioner og sprog.

## Fejlfinding

| Problem | Løsning |
|---------|----------|
| Pluginet er ikke online | Kontrollér brokerens IP-adresse, port, brugernavn og adgangskode; Client ID må kun forekomme én gang |
| Din subscription forbliver tom | Sammenlign serienummeret i topic med bridgens log; kontrollér, at bridgen kører |
| Teksten kommer frem, men Command Recognition viser 0 | Sammenlign mønsteret med tabellen, også mellemrummet efter kolonet |
| En kommando har ingen virkning | I bridgens log står `Command received` med den modtagne tekst. Mangler linjen, så kontrollér topic; følges den af `Invalid value`, så kontrollér stavemåden |
| En koblet enhed følger ikke med | Send kommandoen til zonens Master |

Sådan ser du, hvad bridgen offentliggør, uafhængigt af Loxone:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Alle topics, værdier og indstillinger: [hovedvejledningen](../../README.md#mqtt-topics) (på engelsk)
