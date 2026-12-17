🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · **CS** · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — AI Neural Control System s podanou patentovou přihláškou (aktivní ochrana proti radonu a větrání řízené podle rosného bodu).

# homebridge-ambientika

**Apple Home pro větrací jednotky Ambientika**

Tento plugin pro [Homebridge](https://homebridge.io) přináší Ambientika SMART a OFFICE do aplikace Domácnost od Applu. Pracuje společně s [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): bridge jednotky čte a ovládá, plugin je zobrazuje v HomeKitu.

## Co se objeví v aplikaci Domácnost

Každá jednotka z vašeho účtu Ambientika se objeví sama, jako čistička vzduchu s názvem místnosti:

| V aplikaci Domácnost | Funkce |
|---|---|
| Zapnuto / Vypnuto | Vypnuto je režim Off. Zapnutí vrátí poslední režim, a pokud žádný není, režim Smart. |
| Automaticky / Ručně | Automaticky je režim SMART: jednotka se řídí sama podle svých senzorů. Ručně je rekuperace tepla na zvoleném stupni. |
| Stupeň ventilátoru | Nízký, střední, vysoký (33 / 66 / 100 %). Volbou stupně se přepne na ruční rekuperaci tepla, protože v režimu SMART si jednotka volí stupeň sama. |
| Vlhkost, teplota, kvalita vzduchu | Hodnoty senzorů jednotky. |
| Filtr | Ukazuje, kdy je nutná údržba filtrů. |
| NeuraCell-X® | Samostatné příslušenství se dvěma senzory: aktivní ochrana proti radonu, větrání pozastavené řízením podle rosného bodu. |

**Spřažené jednotky:** Slave běží s Masterem své zóny. Co nastavíte na dlaždici jednotky Slave, odešle se jejímu Masterovi.

**Žádná odezva:** zobrazuje se, dokud je jednotka nebo bridge offline, místo hodnot, které už neplatí.

## Předpoklady

1. Jednotky jsou **nastavené v aplikaci Ambientika** a fungují v ní.
2. [Homebridge](https://homebridge.io) 1.6 nebo novější, také 2.x.
3. Běží [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) a MQTT broker.

## Instalace

1. Otevřete rozhraní Homebridge a přejděte na **Plugins**.
2. Vyhledejte **homebridge-ambientika** a nainstalujte jej.
3. V nastavení pluginu zadejte adresu svého MQTT brokeru, s uživatelským jménem a heslem, pokud je broker vyžaduje.
4. Restartujte Homebridge. Jednotky se objeví v aplikaci Domácnost.

Bez rozhraní: nainstalujte plugin přes npm a přidejte platformu do `config.json`:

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

| Volba | Výchozí | Význam |
|---|---|---|
| `mqttHost` | `localhost` | Název hostitele nebo IP adresa MQTT brokeru |
| `mqttPort` | `1883` | Port MQTT brokeru |
| `mqttUsername`, `mqttPassword` | | Přihlašovací údaje MQTT brokeru; prázdné, pokud povoluje přístup bez nich |
| `topicPrefix` | `ambientika` | Předpona topiců bridge; měňte jen tehdy, pokud jste ji změnili tam |
| `discoveryPrefix` | `homeassistant` | Odtud plugin čte názvy místností nových jednotek (předpona discovery bridge) |

## Siri

Siri rozumí běžným povelům v jazycích, které podporuje, například anglicky:

- "Hey Siri, turn off the ventilation."
- "Hey Siri, what is the humidity in the bedroom?"

## Google Home a Amazon Alexa

Pro Google Home a Amazon Alexa použijte [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): tam jsou k dispozici ventilátor se svými stupni a senzory. Rozšíření Homebridge pro Google a Alexu předávají z čističky vzduchu jen část: `homebridge-alexa` zapnutí/vypnutí a teplotu, `homebridge-gsh` teplotu a vlhkost.

## S cloudem nebo bez něj

Ambientika MQTT Bridge čte a ovládá jednotky přes cloud Ambientika, proto potřebuje internet.

Pro pokročilé uživatele, kteří chtějí být nezávislí na našich serverech: plugin funguje beze změn s [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) v lokálním režimu (`HA_DISCOVERY_PROFILE=addon`). Jednotky pak komunikují přímo s vaším domácím serverem, zcela bez cloudu. V lokálním režimu používejte u spřažené zóny dlaždici Mastera.

## Řešení potíží

| Problém | Řešení |
|---|---|
| Neobjeví se žádná jednotka | Zkontrolujte adresu a přihlašovací údaje MQTT brokeru v nastavení pluginu a to, zda bridge běží. V protokolu Homebridge je `Connected to MQTT broker`. |
| Jednotka ukazuje „Žádná odezva“ | Jednotka nebo bridge je offline. Zkontrolujte jednotku v aplikaci Ambientika a protokol bridge. |
| Jednotka se jmenuje `Ambientika <serial>` | Název místnosti nebyl při přidání jednotky k dispozici. Přejmenujte ji v aplikaci Domácnost. |

## Licence

MIT

*NeuraCell-X&reg; je registrovaná ochranná známka společnosti S&uuml;dwind / Ambientika. Podána patentová přihláška.*
