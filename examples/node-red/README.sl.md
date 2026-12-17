🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · **SL**

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; AI Neural Control System v postopku patentiranja (aktivna zaščita pred radonom in prezračevanje glede na rosišče).

# Ambientika – flow za Node-RED

Ta mapa vsebuje flow za Node-RED za uvoz. Prikazuje vrednosti vaših naprav Ambientika in jih upravlja prek [Ambientika MQTT Bridge](../../README.md).

## Pogoji

1. Naprave so **nastavljene v aplikaciji Ambientika** in tam delujejo.
2. Delujeta **Ambientika MQTT Bridge** in **posrednik (broker) MQTT**, glejte »Quick Start« v [glavnih navodilih](../../README.md). Datoteka compose zažene oba.
3. Nameščen je **Node-RED** (samostojno, kot dodatek v Home Assistantu ali na Raspberry Pi).

## Uvoz flowa

1. Odprite Node-RED v brskalniku (običajno `http://localhost:1880`).
2. Meni zgoraj desno → **Import**.
3. Izberite datoteko [`ambientika-flow.json`](ambientika-flow.json) ali prilepite njeno vsebino.
4. Dvokliknite vozlišče **Local MQTT Broker** in vnesite naslov svojega posrednika, s prijavnimi podatki, če jih ima.
5. Kliknite **Deploy**.

## Kaj vsebuje flow

| Del | Funkcija |
|---|---|
| Vrednosti naprav | Bere `ambientika/+/state` in v stranski vrstici za razhroščevanje prikaže način, stopnjo, temperaturo, vlažnost, kakovost zraka in filter vsake naprave. |
| Katero napravo upravljajo gumbi | Prvo napravo Master, ki se javi. Za drugo napravo vnesite njeno serijsko številko v vozlišče **Use this unit** in pritisnite njegov gumb. Pri povezanem območju izberite napravo Master. |
| Način delovanja | Gumbi za Smart (priporočeno), Auto, Noč, odvod zraka 20 minut in Izklop. |
| Stopnja ventilatorja | Low, Medium, High. Pošlje se skupaj z ročno rekuperacijo toplote, ker v načinih Smart in Auto naprava stopnjo izbira sama. |
| Prag vlažnosti | Dry, Normal, Moist: prag senzorja vlažnosti naprave. |
| Urnik | Primer: nočni način ob 22.00, način Smart ob 7.00. Čase spremenite v dveh vozliščih inject. |
| Vzdrževanje filtrov | Eno obvestilo, ko postane potrebno vzdrževanje filtrov naprave. |
| Brez povezave | Obvestilo, ko naprava ali bridge izgubi povezavo in ko se vrne. |
| NeuraCell-X&reg; | Stanje zaščite pred radonom in krmiljenja glede na rosišče, z opozorilom, ko se eno od njiju vklopi. |

## Teme MQTT, ki jih flow uporablja

| Topic | Smer | Vsebina |
|---|---|---|
| `ambientika/<serial>/state` | vhod | vse vrednosti naprave (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | vhod | `online` / `offline` |
| `ambientika/neuracell/state` | vhod | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | izhod | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | izhod | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | izhod | `Dry`, `Normal`, `Moist` |

Vse teme, vrednosti in nastavitve: [glavna navodila](../../README.md#mqtt-topics) (v angleščini)

## Obvestila na telefon

Obvestila se končajo v vozlišču debug. Njihov izhod povežite z vozliščem za Telegram, Pushover ali e-pošto (na primer `node-red-contrib-telegrambot`), da jih prejmete na telefon.

## Z oblakom ali brez njega

Ambientika MQTT Bridge bere in upravlja naprave prek oblaka Ambientika, zato potrebuje internet.

Za napredne uporabnike, ki želijo biti neodvisni od naših strežnikov: flow brez sprememb deluje z [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) v lokalnem načinu (`HA_DISCOVERY_PROFILE=addon`). Naprave nato komunicirajo neposredno z vašim domačim strežnikom, povsem brez oblaka.

## Licenca

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; je registrirana blagovna znamka podjetja S&uuml;dwind / Ambientika. V postopku patentiranja.*
