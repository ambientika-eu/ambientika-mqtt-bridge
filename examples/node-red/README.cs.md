🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · **CS** · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; AI Neural Control System s podanou patentovou přihláškou (aktivní ochrana proti radonu a větrání řízené podle rosného bodu).

# Ambientika – flow pro Node-RED

Tato složka obsahuje flow pro Node-RED k importu. Zobrazuje hodnoty vašich jednotek Ambientika a ovládá je přes [Ambientika MQTT Bridge](../../README.md).

## Předpoklady

1. Jednotky jsou **nastavené v aplikaci Ambientika** a fungují v ní.
2. Běží **Ambientika MQTT Bridge** a **MQTT broker**, viz „Quick Start“ v [hlavním návodu](../../README.md). Soubor compose spustí obojí.
3. Je nainstalován **Node-RED** (samostatně, jako doplněk v Home Assistant nebo na Raspberry Pi).

## Import flow

1. Otevřete Node-RED v prohlížeči (obvykle `http://localhost:1880`).
2. Nabídka vpravo nahoře → **Import**.
3. Vyberte soubor [`ambientika-flow.json`](ambientika-flow.json) nebo vložte jeho obsah.
4. Dvakrát klikněte na uzel **Local MQTT Broker** a zadejte adresu svého brokeru, s přihlašovacími údaji, pokud je má.
5. Klikněte na **Deploy**.

## Co flow obsahuje

| Část | Funkce |
|---|---|
| Hodnoty jednotek | Čte `ambientika/+/state` a v panelu ladění zobrazuje režim, stupeň, teplotu, vlhkost, kvalitu vzduchu a filtr každé jednotky. |
| Kterou jednotku tlačítka ovládají | Prvního Mastera, který se ohlásí. Chcete-li zvolit jinou jednotku, zadejte její sériové číslo v uzlu **Use this unit** a stiskněte jeho tlačítko. U spřažené zóny zvolte Mastera. |
| Provozní režim | Tlačítka pro Smart (doporučeno), Auto, Noc, odtah na 20 minut a Vypnuto. |
| Stupeň ventilátoru | Low, Medium, High. Odesílá se společně s ruční rekuperací tepla, protože v režimech Smart a Auto si jednotka volí stupeň sama. |
| Práh vlhkosti | Dry, Normal, Moist: práh senzoru vlhkosti jednotky. |
| Časový plán | Příklad: noční režim ve 22:00, režim Smart v 07:00. Časy změníte ve dvou uzlech inject. |
| Údržba filtrů | Jedno oznámení, když je nutná údržba filtrů jednotky. |
| Offline | Oznámení, když jednotka nebo bridge přejde do stavu offline, a když je zpět. |
| NeuraCell-X&reg; | Stav ochrany proti radonu a řízení podle rosného bodu, s upozorněním, když se jedno z nich spustí. |

## MQTT topicy, které flow používá

| Topic | Směr | Obsah |
|---|---|---|
| `ambientika/<serial>/state` | vstup | všechny hodnoty jednotky (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | vstup | `online` / `offline` |
| `ambientika/neuracell/state` | vstup | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | výstup | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | výstup | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | výstup | `Dry`, `Normal`, `Moist` |

Všechny topicy, hodnoty a nastavení: [hlavní návod](../../README.md#mqtt-topics) (anglicky)

## Oznámení do telefonu

Oznámení končí v uzlu debug. Propojte jejich výstup s uzlem pro Telegram, Pushover nebo e-mail (například `node-red-contrib-telegrambot`), abyste je dostávali do telefonu.

## S cloudem nebo bez něj

Ambientika MQTT Bridge čte a ovládá jednotky přes cloud Ambientika, proto potřebuje internet.

Pro pokročilé uživatele, kteří chtějí být nezávislí na našich serverech: flow funguje beze změn s [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) v lokálním režimu (`HA_DISCOVERY_PROFILE=addon`). Jednotky pak komunikují přímo s vaším domácím serverem, zcela bez cloudu.

## Licence

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; je registrovaná ochranná známka společnosti S&uuml;dwind / Ambientika. Podána patentová přihláška.*
