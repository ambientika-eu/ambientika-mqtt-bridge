🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · **SL**

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — AI Neural Control System v postopku patentiranja (aktivna zaščita pred radonom in prezračevanje glede na rosišče).

# homebridge-ambientika

**Apple Home za prezračevalne naprave Ambientika**

Ta vtičnik za [Homebridge](https://homebridge.io) pripelje Ambientika SMART in OFFICE v Applovo aplikacijo Dom. Deluje skupaj z [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): bridge naprave bere in upravlja, vtičnik jih prikaže v HomeKitu.

## Kaj se prikaže v aplikaciji Dom

Vsaka naprava vašega računa Ambientika se prikaže sama, kot čistilnik zraka z imenom prostora:

| V aplikaciji Dom | Funkcija |
|---|---|
| Vklop / Izklop | Izklop je način Off. Vklop vrne zadnji način, če ga ni, način Smart. |
| Samodejno / Ročno | Samodejno je način SMART: naprava se s svojimi senzorji uravnava sama. Ročno je rekuperacija toplote na izbrani stopnji. |
| Stopnja ventilatorja | Nizka, srednja, visoka (33 / 66 / 100 %). Z izbiro stopnje preklopite na ročno rekuperacijo toplote, ker v načinu SMART naprava stopnjo izbira sama. |
| Vlažnost zraka, temperatura, kakovost zraka | Vrednosti senzorjev naprave. |
| Filter | Pokaže, kdaj je potrebno vzdrževanje filtrov. |
| NeuraCell-X® | Samostojen pripomoček z dvema senzorjema: zaščita pred radonom aktivna, prezračevanje začasno ustavljeno zaradi krmiljenja glede na rosišče. |

**Povezane naprave:** Slave deluje z napravo Master svojega območja. Kar nastavite na ploščici naprave Slave, se pošlje njeni napravi Master.

**Ni odziva:** prikazano, dokler je naprava ali bridge brez povezave, namesto vrednosti, ki ne držijo več.

## Pogoji

1. Naprave so **nastavljene v aplikaciji Ambientika** in tam delujejo.
2. [Homebridge](https://homebridge.io) 1.6 ali novejši, tudi 2.x.
3. Delujeta [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) in posrednik MQTT.

## Namestitev

1. Odprite vmesnik Homebridge in pojdite na **Plugins**.
2. Poiščite **homebridge-ambientika** in ga namestite.
3. V nastavitvah vtičnika vnesite naslov svojega posrednika MQTT, z uporabniškim imenom in geslom, če ju posrednik zahteva.
4. Znova zaženite Homebridge. Naprave se prikažejo v aplikaciji Dom.

Brez vmesnika: vtičnik namestite z npm in platformo dodajte v `config.json`:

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

| Možnost | Privzeto | Pomen |
|---|---|---|
| `mqttHost` | `localhost` | Ime gostitelja ali naslov IP posrednika MQTT |
| `mqttPort` | `1883` | Vrata posrednika MQTT |
| `mqttUsername`, `mqttPassword` | | Prijavni podatki posrednika MQTT; prazno, če dovoljuje dostop brez njih |
| `topicPrefix` | `ambientika` | Predpona tem bridgea; spremenite jo le, če ste jo spremenili tam |
| `discoveryPrefix` | `homeassistant` | Od tod vtičnik bere imena prostorov novih naprav (predpona discovery bridgea) |

## Siri

Siri razume običajne ukaze v jezikih, ki jih podpira, na primer v angleščini:

- "Hey Siri, turn off the ventilation."
- "Hey Siri, what is the humidity in the bedroom?"

## Google Home in Amazon Alexa

Za Google Home in Amazon Alexa uporabite [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): tam so na voljo ventilator s svojimi stopnjami in senzorji. Razširitvi Homebridge za Google in Alexo posredujeta le del čistilnika zraka: `homebridge-alexa` vklop/izklop in temperaturo, `homebridge-gsh` temperaturo in vlažnost.

## Z oblakom ali brez njega

Ambientika MQTT Bridge bere in upravlja naprave prek oblaka Ambientika, zato potrebuje internet.

Za napredne uporabnike, ki želijo biti neodvisni od naših strežnikov: vtičnik brez sprememb deluje z [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) v lokalnem načinu (`HA_DISCOVERY_PROFILE=addon`). Naprave nato komunicirajo neposredno z vašim domačim strežnikom, povsem brez oblaka. V lokalnem načinu za povezano območje uporabite ploščico naprave Master.

## Odpravljanje težav

| Težava | Rešitev |
|---|---|
| Ne prikaže se nobena naprava | Preverite naslov in prijavne podatke posrednika MQTT v nastavitvah vtičnika ter ali bridge deluje. V dnevniku Homebridge je `Connected to MQTT broker`. |
| Naprava kaže »Ni odziva« | Naprava ali bridge je brez povezave. Preverite napravo v aplikaciji Ambientika in dnevnik bridgea. |
| Naprava se imenuje `Ambientika <serial>` | Ime prostora ob dodajanju naprave še ni bilo na voljo. Preimenujte jo v aplikaciji Dom. |

## Licenca

MIT

*NeuraCell-X&reg; je registrirana blagovna znamka podjetja S&uuml;dwind / Ambientika. V postopku patentiranja.*
