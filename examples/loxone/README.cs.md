🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · **CS** · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; AI Neural Control System s podanou patentovou přihláškou (aktivní ochrana proti radonu a větrání řízené podle rosného bodu).

# Ambientika – Návod pro Loxone

Tento návod popisuje, jak propojit Ambientika SMART a OFFICE s **Miniserverem Loxone** pomocí [Ambientika MQTT Bridge](../../README.md) a pluginu MQTT v Loxone Config.

## Rychlá cesta: hotové šablony

[Ambientika Gateway](../../gateway/README.md) vytvoří šablony pro Loxone Config pro vaše jednotky: virtuální HTTP vstupy pro všechny hodnoty a virtuální výstupy pro všechny povely, s již vyplněnou adresou. Importujete dva soubory na jednotku. Funguje s každým Miniserverem, i bez MQTT pluginu a bez jeho limitu 16 odběrů.

Spusťte ji příkazem `docker compose --profile gateway up -d --build`, otevřete `http://<server>:8099` a stáhněte si tam šablony. Zbytek tohoto návodu popisuje ruční postup s MQTT pluginem.

## Struktura

```
Jednotky Ambientika (Wi-Fi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / domácí server, stále zapnutý)
        |
        v
MQTT broker             (např. Mosquitto, může běžet na stejném počítači)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

Bridge čte a ovládá jednotky přes cloud Ambientika, proto potřebuje internet. Kabely k jednotkám nejsou potřeba. Funguje to i zcela bez cloudu, viz [Bez cloudu](#local).

## Předpoklady

1. Jednotky jsou **nastavené v aplikaci Ambientika** a fungují v ní.
2. Běží **Ambientika MQTT Bridge** a **MQTT broker**, viz „Quick Start“ v [hlavním návodu](../../README.md). Soubor compose spustí obojí.
3. **Miniserver Loxone, který podporuje plugin MQTT**. Miniserver Gen. 1 jej nepodporuje, viz [dokumentace Loxone](https://www.loxone.com/enen/kb/mqtt/).
4. Verze **Loxone Config**, která obsahuje plugin MQTT.

Plugin se připojuje k jednomu brokeru a umožňuje **16 odběrů (Subscription) a 16 Publish** na Miniserver. Jeden odběr na jednotku stačí, protože všechny hodnoty přicházejí v jedné zprávě.

### Sériové číslo

Ve všech topicích nahraďte `<serial>` sériovým číslem své jednotky. Bridge zapisuje sériová čísla při spuštění do protokolu (`docker compose logs ambientika-bridge`). `ambientika` je výchozí předpona (`MQTT_TOPIC_PREFIX`).

### Spřažené jednotky

Jednotky jedné zóny běží společně se svým **Masterem**. Pro zónu odebírejte hodnoty Mastera a příkazy posílejte jen Masterovi; jednotky Slave jej následují.

---

## Krok 1: přidání pluginu MQTT

1. Otevřete **Loxone Config** a připojte se k Miniserveru.
2. Přidejte plugin **MQTT** mezi síťová zařízení (**Network Periphery**).
3. Zadejte nastavení:

| Nastavení | Hodnota |
|---------|-------|
| Broker address | IP adresa vašeho MQTT brokeru, např. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | název, který nepoužívá žádný jiný MQTT klient, např. `loxone-miniserver` |
| Username / Password | podle nastavení brokeru; prázdné, pokud povoluje anonymní přístup |

4. Uložte do Miniserveru a zkontrolujte **Onlinestatus** pluginu.

---

## Krok 2: příjem hodnot

Pod pluginem vytvořte pro každou jednotku (u zóny: pro Mastera) odběr (**Subscription**):

| Objekt | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Dodává text podobný tomuto (zkráceno):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Čísla: blok Command Recognition

Propojte odběr s textovým vstupem **T** bloku **Command Recognition** (rozpoznání příkazu), jeden blok na hodnotu. Do vlastností zadejte tento vzor:

| Hodnota | Command Recognition | Výsledek |
|-------|---------------------|--------|
| Teplota | `\i"temperature": \i\v` | °C |
| Vlhkost | `\i"humidity": \i\v` | % |
| Provozní režim | `\i"operating_mode_num": \i\v` | 0 - 11, viz tabulka v kroku 3 |
| Stupeň ventilátoru | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Kvalita vzduchu | `\i"air_quality_num": \i\v` | 4 = velmi dobrá, 3 = dobrá, 2 = střední, 1 = horší, 0 = špatná |
| Filtr | `\i"filter_status_num": \i\v` | 0 = dobrý, 1 = střední, 2 = znečištěný (nutná údržba filtru) |

Uvozovky, dvojtečku i mezeru za ní převezměte přesně tak, jak je uvedeno.

Pole má hodnotu `null`, dokud pro něj neexistuje číslo, například `fan_speed_num`, když jednotka běží na vlastním nočním stupni.

### 2.2 - Hodnoty ano/ne: blok Status

Command Recognition čte čísla, nikoli `true` a `false`. V tom případě propojte odběr se vstupem bloku **Status** a použijte operátor `*=` (obsahuje):

| Podmínka | Hodnota stavu |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| jinak | 0 |

Výstup **Val** má pak hodnotu 1, dokud je alarm vlhkosti aktivní. Funguje to s každým textem zprávy, např. `"fan_speed": "Night"`.

### 2.3 - Běží bridge? (volitelné)

| Objekt | Topic | Text |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Text vyhodnoťte blokem Status (I1 `==` `online`).

---

## Krok 3: odesílání příkazů

Pod pluginem vytvořte pro každý příkaz **Publish**:

| Příkaz | Topic | Povolené texty |
|--------|-------|----------------|
| Provozní režim | `ambientika/<serial>/set/operating_mode` | viz tabulka níže |
| Stupeň ventilátoru | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Práh vlhkosti | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Soumrakový senzor | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Reset filtru | `ambientika/<serial>/set/reset_filter` | libovolný text, např. `1` |

Text se odesílá tak, jak je, bez uvozovek. Rozlišují se velká a malá písmena.

V režimech `Smart` a `Auto` si jednotka volí stupeň sama. Chcete-li stupeň nastavit z Loxone, použijte jej společně s `ManualHeatRecovery`.

### Provozní režimy

| `operating_mode_num` | Odesílaný text | Význam |
|---|---|---|
| 0 | `Smart` | Režim SMART, jednotka se řídí sama podle svých senzorů (doporučeno) |
| 1 | `Auto` | Automatika |
| 2 | `ManualHeatRecovery` | Rekuperace tepla na zvoleném stupni |
| 3 | `Night` | Noční režim |
| 4 | `AwayHome` | Mimo domov |
| 5 | `Surveillance` | Sledování |
| 6 | `TimedExpulsion` | Odtah po dobu 20 minut, poté návrat do předchozího režimu |
| 7 | `Expulsion` | Trvalý odtah |
| 8 | `Intake` | Trvalý přívod |
| 9 | `MasterSlaveFlow` | Stálý proud vzduchu od Mastera ke Slave |
| 10 | `SlaveMasterFlow` | Stálý proud vzduchu od Slave k Masterovi |
| 11 | `Off` | Vypnuto |

### Od čísla k textu: blok Status

Bloky Loxone obvykle pracují s čísly, bridge očekává text. Překládá blok **Status**: propojte jeho textový výstup **Txt** s Publish. Příklad s blokem **Radio Buttons** pro aplikaci:

| Podmínka | Text stavu |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Více hodnot v jednom příkazu

Režim a stupeň lze odeslat i společně jako objekt JSON na topic `ambientika/<serial>/set`. Stačí k tomu jediný Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Krok 4: příklady

V režimu SMART se jednotky řídí samy. Loxone se nejvíce hodí pro to, co jednotky vědět nemohou.

**Odtah v koupelně stisknutím tlačítka**

    [Tlačítko] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

Jednotka odsává 20 minut a pak se sama vrátí do předchozího režimu.

**Noc a den**

    [Noc] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Den] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Údržba filtru jako oznámení**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Oznámení]

Přijaté hodnoty nepropojujte přímo zpět s Publish téže jednotky, jinak Loxone přepíše změny provedené v aplikaci nebo dálkovým ovladačem.

---

<a id="local"></a>
## Bez cloudu (pro pokročilé uživatele)

Vše v tomto návodu funguje i **zcela bez cloudu Ambientika**, nezávisle na našich serverech: s [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) v lokálním režimu. Jednotky pak komunikují přímo s vaším domácím serverem.

1. Jednotky jednou nastavte v aplikaci Ambientika, včetně zón, Mastera a Slave.
2. Ve složce Local App vytvořte soubor `.env` z `env.local.example.txt` a přidejte tento řádek: `HA_DISCOVERY_PROFILE=addon`
3. Zastavte MQTT Bridge a místo ní spusťte Local App v lokálním režimu: `docker compose -f docker-compose.local.yml up -d --build`
4. Přesměrujte jednotky na svůj domácí server, jak je popsáno zde: [Lokální režim bez serveru](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.cs.md)

Lokální bridge pak používá stejné topicy, hodnoty a příkazy jako v tomto návodu. Jsou tu tři rozdíly:

- Režim a stupeň posílejte zvlášť; společný příkaz JSON není k dispozici.
- Stav NeuraCell-X&reg; je na tomto topicu, bez pole `override_active`: `ambientika/neuracell/addon_state`
- Jednotky nedostávají ze serveru údaje o počasí.

---

## NeuraCell-X&reg;

S měřičem radonu Ambientika nebo s řízením podle rosného bodu (Taupunktsteuerung) zveřejňuje NeuraCell-X&reg; (podána patentová přihláška) svůj stav jako JSON. Vytvořte **Subscription** s topicem `ambientika/neuracell/state`:

| Hodnota | Blok | Vzor nebo podmínka |
|-------|-------|----------------------|
| Ochrana proti radonu aktivní | Status | I1 `*=` `"radon_protection": true` |
| Větrání pozastaveno, vzduch je příliš vlhký | Status | I1 `*=` `"dewpoint_block": true` |
| Některá ochrana aktivní | Status | I1 `*=` `"override_active": true` |
| Hodnota radonu v Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Rosný bod uvnitř v °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Rosný bod venku v °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Dokud je ochrana proti radonu aktivní, řídí NeuraCell-X&reg; ventilátory tak, aby v místnosti vznikla přetlaková zóna. Režimy odeslané během této doby se použijí po skončení ochrany (20minutový odtah se nedohání).

*NeuraCell-X&reg; je registrovaná ochranná známka společnosti S&uuml;dwind / Ambientika. Podána patentová přihláška.*

---

## Dobré vědět

- **Zpoždění:** bridge čte jednotky každých 30 sekund (`POLL_INTERVAL`) a Loxone vyhodnocuje odběr nejvýše každé 2 sekundy. Změna provedená v aplikaci se proto v Loxone objeví po krátké chvíli.
- **Příkazy bez retain:** broker by uložený příkaz doručil znovu při každém spuštění bridge. Pro topicy pod `/set` nechte *retain* vypnuté.
- **Názvy v Loxone Config** se mohou podle verze a jazyka mírně lišit.

## Řešení potíží

| Problém | Řešení |
|---------|----------|
| Plugin není online | Zkontrolujte IP adresu, port, uživatelské jméno a heslo brokeru; Client ID se smí vyskytnout jen jednou |
| Odběr zůstává prázdný | Porovnejte sériové číslo v topicu s protokolem bridge; ověřte, že bridge běží |
| Text přichází, ale Command Recognition ukazuje 0 | Porovnejte vzor s tabulkou, včetně mezery za dvojtečkou |
| Příkaz nemá žádný účinek | V protokolu bridge je `Command received` s přijatým textem. Pokud řádek chybí, zkontrolujte topic; pokud následuje `Invalid value`, zkontrolujte zápis |
| Spřažená jednotka nereaguje | Pošlete příkaz Masterovi zóny |

Takto uvidíte, co bridge zveřejňuje, nezávisle na Loxone:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Všechny topicy, hodnoty a nastavení: [hlavní návod](../../README.md#mqtt-topics) (anglicky)
