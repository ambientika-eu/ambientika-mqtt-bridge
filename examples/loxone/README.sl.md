🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · **SL**

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; AI Neural Control System v postopku patentiranja (aktivna zaščita pred radonom in prezračevanje glede na rosišče).

# Ambientika – Navodila za Loxone

Ta navodila opisujejo, kako Ambientika SMART in OFFICE povežete z **Loxone Miniserverjem** prek [Ambientika MQTT Bridge](../../README.md) in vtičnika MQTT v programu Loxone Config.

## Hitra pot: pripravljene predloge

[Ambientika Gateway](../../gateway/README.md) ustvari predloge za Loxone Config za vaše naprave: virtualne HTTP-vhode za vse vrednosti in virtualne izhode za vse ukaze, z že vpisanim naslovom. Uvozite dve datoteki na napravo. Deluje z vsakim Miniserverjem, tudi brez vtičnika MQTT in brez njegove omejitve 16 naročnin.

Zaženite ga z `docker compose --profile gateway up -d --build`, odprite `http://<server>:8099` in tam prenesite predloge. Preostanek teh navodil opisuje ročno pot z vtičnikom MQTT.

## Zgradba

```
Naprave Ambientika (Wi-Fi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / domači strežnik, vedno vklopljen)
        |
        v
MQTT broker             (npr. Mosquitto, lahko deluje na istem računalniku)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

Bridge bere in upravlja naprave prek oblaka Ambientika, zato potrebuje internet. Kabli do naprav niso potrebni. Deluje tudi povsem brez oblaka, glejte [Brez oblaka](#local).

## Pogoji

1. Naprave so **nastavljene v aplikaciji Ambientika** in tam delujejo.
2. Delujeta **Ambientika MQTT Bridge** in **posrednik (broker) MQTT**, glejte »Quick Start« v [glavnih navodilih](../../README.md). Datoteka compose zažene oba.
3. **Loxone Miniserver, ki podpira vtičnik MQTT**. Miniserver Gen. 1 ga ne podpira, glejte [dokumentacijo Loxone](https://www.loxone.com/enen/kb/mqtt/).
4. Različica programa **Loxone Config**, ki vsebuje vtičnik MQTT.

Vtičnik se poveže z enim posrednikom in dovoljuje **16 naročnin (Subscription) in 16 objav (Publish)** na Miniserver. Ena naročnina na napravo zadostuje, ker vse vrednosti prispejo v enem sporočilu.

### Serijska številka

V vseh temah (topic) zamenjajte `<serial>` s serijsko številko svoje naprave. Bridge ob zagonu zapiše serijske številke v dnevnik (`docker compose logs ambientika-bridge`). `ambientika` je privzeta predpona (`MQTT_TOPIC_PREFIX`).

### Povezane naprave

Naprave enega območja delujejo skupaj s svojo napravo **Master**. Za vsako območje uporabite naročnino naprave Master in ukaze pošiljajte samo njej; naprave Slave ji sledijo.

---

## 1. korak: dodajanje vtičnika MQTT

1. Odprite **Loxone Config** in se povežite z Miniserverjem.
2. Med omrežne naprave (**Network Periphery**) dodajte vtičnik **MQTT**.
3. Vnesite nastavitve:

| Nastavitev | Vrednost |
|---------|-------|
| Broker address | naslov IP vašega posrednika MQTT, npr. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | ime, ki ga ne uporablja noben drug odjemalec MQTT, npr. `loxone-miniserver` |
| Username / Password | kot je nastavljeno v posredniku; prazno, če dovoljuje anonimni dostop |

4. Shranite v Miniserver in preverite **Onlinestatus** vtičnika.

---

## 2. korak: prejemanje vrednosti

Pod vtičnikom ustvarite naročnino (**Subscription**) za vsako napravo (za območje: za napravo Master):

| Objekt | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Vrne besedilo, podobno temu (skrajšano):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Števila: blok Command Recognition

Naročnino povežite z besedilnim vhodom **T** bloka **Command Recognition** (prepoznavanje ukazov), en blok na vrednost. V lastnosti vnesite ta vzorec:

| Vrednost | Command Recognition | Rezultat |
|-------|---------------------|--------|
| Temperatura | `\i"temperature": \i\v` | °C |
| Vlažnost zraka | `\i"humidity": \i\v` | % |
| Način delovanja | `\i"operating_mode_num": \i\v` | 0 - 11, glejte tabelo v 3. koraku |
| Stopnja ventilatorja | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Kakovost zraka | `\i"air_quality_num": \i\v` | 4 = zelo dobra, 3 = dobra, 2 = srednja, 1 = slabša, 0 = slaba |
| Filter | `\i"filter_status_num": \i\v` | 0 = dober, 1 = srednji, 2 = umazan (potrebno je vzdrževanje filtra) |

Narekovaje, dvopičje in presledek za njim prepišite natanko tako, kot je prikazano.

Polje je `null`, dokler zanj ni števila, na primer `fan_speed_num`, ko naprava deluje na lastni nočni stopnji.

### 2.2 - Vrednosti da/ne: blok Status

Command Recognition bere števila, ne pa `true` in `false`. V tem primeru naročnino povežite z vhodom bloka **Status** in uporabite operator `*=` (vsebuje):

| Pogoj | Vrednost stanja |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| sicer | 0 |

Izhod **Val** je potem 1, dokler je alarm vlažnosti aktiven. To deluje z vsakim besedilom v sporočilu, npr. `"fan_speed": "Night"`.

### 2.3 - Ali bridge deluje? (izbirno)

| Objekt | Topic | Besedilo |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Besedilo ovrednotite z blokom Status (I1 `==` `online`).

---

## 3. korak: pošiljanje ukazov

Pod vtičnikom za vsak ukaz ustvarite **Publish**:

| Ukaz | Topic | Dovoljena besedila |
|--------|-------|----------------|
| Način delovanja | `ambientika/<serial>/set/operating_mode` | glejte spodnjo tabelo |
| Stopnja ventilatorja | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Prag vlažnosti | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Senzor mraka | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Ponastavitev filtra | `ambientika/<serial>/set/reset_filter` | poljubno besedilo, npr. `1` |

Besedilo se pošlje takšno, kot je, brez narekovajev. Velike in male črke se razlikujejo.

V načinih `Smart` in `Auto` naprava sama izbere stopnjo. Če želite stopnjo nastaviti iz Loxona, jo uporabite skupaj z `ManualHeatRecovery`.

### Načini delovanja

| `operating_mode_num` | Besedilo za pošiljanje | Pomen |
|---|---|---|
| 0 | `Smart` | Način SMART, naprava se s svojimi senzorji uravnava sama (priporočeno) |
| 1 | `Auto` | Samodejni način |
| 2 | `ManualHeatRecovery` | Rekuperacija toplote na izbrani stopnji |
| 3 | `Night` | Nočni način |
| 4 | `AwayHome` | Odsotnost |
| 5 | `Surveillance` | Nadzor |
| 6 | `TimedExpulsion` | Odvod zraka 20 minut, nato vrnitev v prejšnji način |
| 7 | `Expulsion` | Stalen odvod zraka |
| 8 | `Intake` | Stalen dovod zraka |
| 9 | `MasterSlaveFlow` | Stalen pretok zraka od naprave Master k napravi Slave |
| 10 | `SlaveMasterFlow` | Stalen pretok zraka od naprave Slave k napravi Master |
| 11 | `Off` | Izklop |

### Od števila do besedila: blok Status

Bloki Loxone večinoma delajo s števili, bridge pa pričakuje besedilo. Prevaja blok **Status**: njegov besedilni izhod **Txt** povežite s Publish. Primer z blokom **Radio Buttons** za aplikacijo:

| Pogoj | Besedilo stanja |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Več vrednosti v enem ukazu

Način in stopnjo lahko pošljete tudi skupaj, kot objekt JSON na temo `ambientika/<serial>/set`. Za to zadostuje en sam Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## 4. korak: primeri

V načinu SMART se naprave uravnavajo same. Loxone je najbolj koristen za tisto, česar naprave ne morejo vedeti.

**Odvod zraka v kopalnici s pritiskom na tipko**

    [Tipka] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

Naprava 20 minut odvaja zrak in se nato sama vrne v prejšnji način.

**Noč in dan**

    [Noč] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Dan] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Vzdrževanje filtra kot obvestilo**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Obvestilo]

Prejetih vrednosti ne povezujte neposredno nazaj s Publish iste naprave, sicer Loxone prepiše spremembe iz aplikacije ali daljinskega upravljalnika.

---

<a id="local"></a>
## Brez oblaka (za napredne uporabnike)

Vse v teh navodilih deluje tudi **povsem brez oblaka Ambientika**, neodvisno od naših strežnikov: z [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) v lokalnem načinu. Naprave nato komunicirajo neposredno z vašim domačim strežnikom.

1. Naprave enkrat nastavite v aplikaciji Ambientika, vključno z območji ter napravami Master in Slave.
2. V mapi Local App ustvarite datoteko `.env` iz `env.local.example.txt` in dodajte to vrstico: `HA_DISCOVERY_PROFILE=addon`
3. Ustavite MQTT Bridge in namesto njega zaženite Local App v lokalnem načinu: `docker compose -f docker-compose.local.yml up -d --build`
4. Naprave preusmerite na domači strežnik, kot je opisano tukaj: [Lokalni način delovanja brez strežnika](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.sl.md)

Lokalni bridge nato uporablja iste teme, vrednosti in ukaze kot v teh navodilih. Razlike so tri:

- Način in stopnjo pošiljajte ločeno; skupni ukaz JSON ni na voljo.
- Stanje NeuraCell-X&reg; je na tej temi, brez polja `override_active`: `ambientika/neuracell/addon_state`
- Naprave s strežnika ne prejemajo vremenskih podatkov.

---

## NeuraCell-X&reg;

Z merilnikom radona Ambientika ali krmiljenjem glede na rosišče (Taupunktsteuerung) NeuraCell-X&reg; (v postopku patentiranja) objavlja svoje stanje kot JSON. Ustvarite **Subscription** s temo `ambientika/neuracell/state`:

| Vrednost | Blok | Vzorec ali pogoj |
|-------|-------|----------------------|
| Zaščita pred radonom aktivna | Status | I1 `*=` `"radon_protection": true` |
| Prezračevanje začasno ustavljeno, zrak je prevlažen | Status | I1 `*=` `"dewpoint_block": true` |
| Katera koli zaščita aktivna | Status | I1 `*=` `"override_active": true` |
| Vrednost radona v Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Rosišče znotraj v °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Rosišče zunaj v °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Dokler je zaščita pred radonom aktivna, NeuraCell-X&reg; krmili ventilatorje tako, da v prostoru nastane območje nadtlaka. Načini, poslani v tem času, se uporabijo, ko se zaščita konča (20-minutni odvod zraka se ne nadomesti).

*NeuraCell-X&reg; je registrirana blagovna znamka podjetja S&uuml;dwind / Ambientika. V postopku patentiranja.*

---

## Dobro je vedeti

- **Zakasnitev:** bridge bere naprave vsakih 30 sekund (`POLL_INTERVAL`), Loxone pa naročnino ovrednoti največ vsaki 2 sekundi. Sprememba v aplikaciji se zato v Loxonu pokaže po kratkem času.
- **Ukazi brez retain:** posrednik bi shranjeni ukaz ob vsakem zagonu bridgea dostavil znova. Za teme pod `/set` pustite *retain* izklopljen.
- **Imena v programu Loxone Config** se lahko glede na različico in jezik nekoliko razlikujejo.

## Odpravljanje težav

| Težava | Rešitev |
|---------|----------|
| Vtičnik ni povezan | Preverite naslov IP, vrata, uporabniško ime in geslo posrednika; Client ID se sme pojaviti samo enkrat |
| Naročnina ostane prazna | Primerjajte serijsko številko v temi z dnevnikom bridgea; preverite, ali bridge deluje |
| Besedilo prispe, Command Recognition pa kaže 0 | Primerjajte vzorec s tabelo, tudi presledek za dvopičjem |
| Ukaz nima učinka | V dnevniku bridgea je `Command received` s prejetim besedilom. Če vrstice ni, preverite temo; če ji sledi `Invalid value`, preverite zapis |
| Povezana naprava ne sledi | Ukaz pošljite napravi Master v območju |

Tako vidite, kaj bridge objavlja, neodvisno od Loxona:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Vse teme, vrednosti in nastavitve: [glavna navodila](../../README.md#mqtt-topics) (v angleščini)
