🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · **NL** · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; het AI Neural Control System waarvoor patent is aangevraagd (actieve radonbescherming en ventilatie op basis van het dauwpunt).

# Ambientika – Handleiding voor Loxone

Deze handleiding beschrijft hoe u Ambientika SMART en OFFICE verbindt met een **Loxone Miniserver** via de [Ambientika MQTT Bridge](../../README.md) en de MQTT-plug-in van Loxone Config.

## De snelle weg: kant-en-klare sjablonen

De [Ambientika Gateway](../../gateway/README.md) maakt de sjablonen voor Loxone Config voor uw units: virtuele HTTP-ingangen voor alle waarden en virtuele uitgangen voor alle commando’s, met het adres al ingevuld. U importeert twee bestanden per unit. Het werkt met elke Miniserver, ook zonder de MQTT-plugin en zonder de grens van 16 subscriptions.

Start hem met `docker compose --profile gateway up -d --build`, open `http://<server>:8099` en download daar de sjablonen. De rest van deze handleiding beschrijft de handmatige weg met de MQTT-plugin.

## Opbouw

```
Ambientika-units (wifi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / thuisserver, altijd aan)
        |
        v
MQTT broker             (bijv. Mosquitto, kan op dezelfde computer draaien)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

De bridge leest en bestuurt de units via de Ambientika-cloud en heeft daarom internet nodig. Kabels naar de units zijn niet nodig. Het werkt ook volledig zonder cloud, zie [Zonder cloud](#local).

## Voorwaarden

1. De units zijn **ingesteld in de Ambientika-app** en werken daar.
2. De **Ambientika MQTT Bridge** en een **MQTT-broker** draaien, zie "Quick Start" in de [hoofdhandleiding](../../README.md). Het compose-bestand start beide.
3. Een **Loxone Miniserver die de MQTT-plug-in ondersteunt**. De Miniserver Gen. 1 ondersteunt die niet, zie de [Loxone-documentatie](https://www.loxone.com/enen/kb/mqtt/).
4. Een versie van **Loxone Config** met de MQTT-plug-in.

De plug-in maakt verbinding met één broker en staat per Miniserver **16 subscriptions en 16 publishes** toe. Eén subscription per unit is genoeg, omdat alle waarden in één bericht binnenkomen.

### Serienummer

Vervang in alle topics `<serial>` door het serienummer van uw unit. De bridge schrijft de serienummers bij het starten in het logboek (`docker compose logs ambientika-bridge`). `ambientika` is het standaardvoorvoegsel (`MQTT_TOPIC_PREFIX`).

### Gekoppelde units

De units van een zone werken samen met hun **Master**. Gebruik per zone de subscription van de Master en stuur opdrachten alleen naar de Master; de Slaves volgen.

---

## Stap 1: MQTT-plug-in toevoegen

1. Open **Loxone Config** en maak verbinding met uw Miniserver.
2. Voeg de plug-in **MQTT** toe onder de netwerkapparatuur (**Network Periphery**).
3. Vul de instellingen in:

| Instelling | Waarde |
|---------|-------|
| Broker address | IP-adres van uw MQTT-broker, bijv. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | een naam die geen andere MQTT-client gebruikt, bijv. `loxone-miniserver` |
| Username / Password | zoals ingesteld in de broker; leeg als anonieme toegang is toegestaan |

4. Sla op in de Miniserver en controleer de **Onlinestatus** van de plug-in.

---

## Stap 2: waarden ontvangen

Maak onder de plug-in voor elke unit (bij een zone: de Master) een **Subscription** aan:

| Object | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Die levert een tekst zoals deze (ingekort):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Getallen: blok Command Recognition

Verbind de subscription met de tekstingang **T** van een blok **Command Recognition** (opdrachtherkenning), één blok per waarde. Vul in de eigenschappen dit patroon in:

| Waarde | Command Recognition | Resultaat |
|-------|---------------------|--------|
| Temperatuur | `\i"temperature": \i\v` | °C |
| Luchtvochtigheid | `\i"humidity": \i\v` | % |
| Bedrijfsmodus | `\i"operating_mode_num": \i\v` | 0 - 11, zie de tabel in stap 3 |
| Ventilatorstand | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Luchtkwaliteit | `\i"air_quality_num": \i\v` | 4 = zeer goed, 3 = goed, 2 = gemiddeld, 1 = matig, 0 = slecht |
| Filter | `\i"filter_status_num": \i\v` | 0 = goed, 1 = gemiddeld, 2 = vervuild (filteronderhoud nodig) |

Neem de aanhalingstekens, de dubbele punt en de spatie erna precies zo over.

Een veld is `null` zolang er geen getal voor is, bijvoorbeeld `fan_speed_num` terwijl de unit in zijn eigen nachtstand draait.

### 2.2 - Ja/nee-waarden: blok Status

Command Recognition leest getallen, geen `true` en `false`. Verbind de subscription in dat geval met een ingang van het blok **Status** en gebruik de operator `*=` (bevat):

| Voorwaarde | Statuswaarde |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| anders | 0 |

De uitgang **Val** is dan 1 zolang het vochtalarm actief is. Dit werkt met elke tekst in het bericht, bijv. `"fan_speed": "Night"`.

### 2.3 - Draait de bridge? (optioneel)

| Object | Topic | Tekst |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Beoordeel de tekst met een Status-blok (I1 `==` `online`).

---

## Stap 3: opdrachten sturen

Maak onder de plug-in voor elke opdracht een **Publish** aan:

| Opdracht | Topic | Toegestane teksten |
|--------|-------|----------------|
| Bedrijfsmodus | `ambientika/<serial>/set/operating_mode` | zie de tabel hieronder |
| Ventilatorstand | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Vochtdrempel | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Schemersensor | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Filterreset | `ambientika/<serial>/set/reset_filter` | willekeurige tekst, bijv. `1` |

De tekst wordt verzonden zoals hij is, zonder aanhalingstekens. Let op hoofdletters en kleine letters.

In `Smart` en `Auto` kiest de unit zelf de ventilatorstand. Gebruik de stand samen met `ManualHeatRecovery` om hem vanuit Loxone in te stellen.

### Bedrijfsmodi

| `operating_mode_num` | Te verzenden tekst | Betekenis |
|---|---|---|
| 0 | `Smart` | SMART-modus, de unit regelt zichzelf met zijn sensoren (aanbevolen) |
| 1 | `Auto` | Automatisch |
| 2 | `ManualHeatRecovery` | Warmteterugwinning in de gekozen stand |
| 3 | `Night` | Nachtmodus |
| 4 | `AwayHome` | Afwezig |
| 5 | `Surveillance` | Bewaking |
| 6 | `TimedExpulsion` | 20 minuten afzuigen, daarna terug naar de vorige modus |
| 7 | `Expulsion` | Continu afzuigen |
| 8 | `Intake` | Continu toevoeren |
| 9 | `MasterSlaveFlow` | Constante luchtstroom van Master naar Slave |
| 10 | `SlaveMasterFlow` | Constante luchtstroom van Slave naar Master |
| 11 | `Off` | Uit |

### Van getal naar tekst: blok Status

Loxone-blokken werken meestal met getallen, de bridge verwacht een tekst. Het blok **Status** vertaalt: verbind de tekstuitgang **Txt** met de Publish. Voorbeeld met een blok **Radio Buttons** voor de app:

| Voorwaarde | Statustekst |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Meerdere waarden in één opdracht

Modus en ventilatorstand kunnen ook samen worden verzonden, als JSON-object naar het topic `ambientika/<serial>/set`. Daarvoor is één Publish genoeg:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Stap 4: voorbeelden

In de SMART-modus regelen de units zichzelf. Loxone is vooral nuttig voor wat de units niet kunnen weten.

**Met een druk op de knop afzuigen in de badkamer**

    [Drukknop] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

De unit zuigt 20 minuten af en gaat daarna vanzelf terug naar de vorige modus.

**Nacht en dag**

    [Nacht] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Dag] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Filteronderhoud als melding**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Melding]

Verbind ontvangen waarden niet rechtstreeks weer met een Publish van dezelfde unit, anders overschrijft Loxone wijzigingen uit de app of van de afstandsbediening.

---

<a id="local"></a>
## Zonder cloud (voor power-users)

Alles in deze handleiding werkt ook **volledig zonder de Ambientika-cloud**, onafhankelijk van onze servers: met de [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) in de lokale modus. De units communiceren dan rechtstreeks met uw thuisserver.

1. Stel de units één keer in via de Ambientika-app, met zones, Master en Slave.
2. Maak in de map van de Local App het bestand `.env` aan op basis van `env.local.example.txt` en voeg deze regel toe: `HA_DISCOVERY_PROFILE=addon`
3. Stop de MQTT Bridge en start in plaats daarvan de Local App in de lokale modus: `docker compose -f docker-compose.local.yml up -d --build`
4. Leid de units om naar uw thuisserver, zoals hier beschreven: [Lokale modus zonder server](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.nl.md)

De lokale bridge gebruikt dan dezelfde topics, waarden en opdrachten als deze handleiding. Er zijn drie verschillen:

- Stuur modus en ventilatorstand apart; de gecombineerde JSON-opdracht is niet beschikbaar.
- De status van NeuraCell-X&reg; staat op dit topic, zonder het veld `override_active`: `ambientika/neuracell/addon_state`
- De units krijgen geen weergegevens van de server.

---

## NeuraCell-X&reg;

Met een Ambientika-radonmeter of de dauwpuntregeling (Taupunktsteuerung) publiceert NeuraCell-X&reg; (patent aangevraagd) zijn status als JSON. Maak een **Subscription** aan met het topic `ambientika/neuracell/state`:

| Waarde | Blok | Patroon of voorwaarde |
|-------|-------|----------------------|
| Radonbescherming actief | Status | I1 `*=` `"radon_protection": true` |
| Ventilatie gepauzeerd, lucht te vochtig | Status | I1 `*=` `"dewpoint_block": true` |
| Een van de beveiligingen actief | Status | I1 `*=` `"override_active": true` |
| Radonwaarde in Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Dauwpunt binnen in °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Dauwpunt buiten in °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Zolang de radonbescherming actief is, regelt NeuraCell-X&reg; de ventilatoren zo dat er in de ruimte een overdrukzone ontstaat. Modi die in deze tijd worden verzonden, worden toegepast zodra de bescherming eindigt (het 20 minuten afzuigen wordt niet ingehaald).

*NeuraCell-X&reg; is een geregistreerd handelsmerk van S&uuml;dwind / Ambientika. Patent aangevraagd.*

---

## Goed om te weten

- **Vertraging:** de bridge leest de units elke 30 seconden (`POLL_INTERVAL`) en Loxone verwerkt een subscription hooguit elke 2 seconden. Een wijziging in de app verschijnt daarom na korte tijd in Loxone.
- **Opdrachten zonder retain:** de broker zou een bewaarde opdracht bij elke start van de bridge opnieuw afleveren. Laat *retain* uit voor de topics onder `/set`.
- **Namen in Loxone Config** kunnen per versie en taal iets afwijken.

## Problemen oplossen

| Probleem | Oplossing |
|---------|----------|
| De plug-in is niet online | Controleer IP-adres, poort, gebruikersnaam en wachtwoord van de broker; de Client ID mag maar één keer voorkomen |
| De subscription blijft leeg | Vergelijk het serienummer in het topic met het logboek van de bridge; controleer of de bridge draait |
| De tekst komt binnen, maar Command Recognition toont 0 | Vergelijk het patroon met de tabel, ook de spatie na de dubbele punt |
| Een opdracht heeft geen effect | In het logboek van de bridge staat `Command received` met de ontvangen tekst. Ontbreekt de regel, controleer dan het topic; volgt er `Invalid value`, controleer dan de schrijfwijze |
| Een gekoppelde unit volgt niet | Stuur de opdracht naar de Master van de zone |

Zo ziet u los van Loxone wat de bridge publiceert:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Alle topics, waarden en instellingen: [hoofdhandleiding](../../README.md#mqtt-topics) (Engels)
