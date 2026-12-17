🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · **PL** · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; zgłoszony do opatentowania AI Neural Control System (aktywna ochrona przed radonem i sterowanie wentylacją według punktu rosy).

# Ambientika – flow dla Node-RED

Ten folder zawiera flow Node-RED do zaimportowania. Pokazuje wartości Twoich urządzeń Ambientika i steruje nimi przez [Ambientika MQTT Bridge](../../README.md).

## Wymagania

1. Urządzenia są **skonfigurowane w aplikacji Ambientika** i tam działają.
2. Działają **Ambientika MQTT Bridge** i **broker MQTT**, patrz „Quick Start” w [głównej instrukcji](../../README.md). Plik compose uruchamia oba.
3. **Node-RED** jest zainstalowany (samodzielnie, jako dodatek w Home Assistant lub na Raspberry Pi).

## Import flow

1. Otwórz Node-RED w przeglądarce (zwykle `http://localhost:1880`).
2. Menu w prawym górnym rogu → **Import**.
3. Wybierz plik [`ambientika-flow.json`](ambientika-flow.json) lub wklej jego zawartość.
4. Kliknij dwukrotnie węzeł **Local MQTT Broker** i wpisz adres swojego brokera oraz dane logowania, jeśli je ma.
5. Kliknij **Deploy**.

## Co zawiera flow

| Część | Działanie |
|---|---|
| Wartości urządzeń | Odczytuje `ambientika/+/state` i pokazuje tryb, bieg, temperaturę, wilgotność, jakość powietrza i filtr każdego urządzenia w panelu debugowania. |
| Którym urządzeniem sterują przyciski | Pierwszym Masterem, który się zgłosi. Aby wybrać inne urządzenie, wpisz jego numer seryjny w węźle **Use this unit** i naciśnij jego przycisk. W sprzężonej strefie wybierz Mastera. |
| Tryb pracy | Przyciski: Smart (zalecany), Auto, Noc, wywiew przez 20 minut i Wyłączone. |
| Bieg wentylatora | Low, Medium, High. Wysyłany razem z ręcznym odzyskiem ciepła, ponieważ w trybach Smart i Auto urządzenie samo wybiera bieg. |
| Próg wilgotności | Dry, Normal, Moist: próg czujnika wilgotności urządzenia. |
| Harmonogram | Przykład: tryb nocny o 22:00, tryb Smart o 07:00. Godziny zmienisz w dwóch węzłach inject. |
| Konserwacja filtrów | Jedno powiadomienie, gdy konserwacja filtrów urządzenia staje się konieczna. |
| Offline | Powiadomienie, gdy urządzenie lub bridge przechodzi w tryb offline, oraz gdy wraca. |
| NeuraCell-X&reg; | Stan ochrony przed radonem i sterowania według punktu rosy, z alertem, gdy jedno z nich się uruchomi. |

## Topiki MQTT używane przez flow

| Topic | Kierunek | Zawartość |
|---|---|---|
| `ambientika/<serial>/state` | wejście | wszystkie wartości urządzenia (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | wejście | `online` / `offline` |
| `ambientika/neuracell/state` | wejście | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | wyjście | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | wyjście | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | wyjście | `Dry`, `Normal`, `Moist` |

Wszystkie topiki, wartości i ustawienia: [główna instrukcja](../../README.md#mqtt-topics) (po angielsku)

## Powiadomienia na telefon

Powiadomienia kończą się w węźle debug. Połącz ich wyjście z węzłem Telegram, Pushover lub e-mail (na przykład `node-red-contrib-telegrambot`), aby otrzymywać je na telefon.

## Z chmurą lub bez

Ambientika MQTT Bridge odczytuje urządzenia i steruje nimi przez chmurę Ambientika, dlatego potrzebuje internetu.

Dla zaawansowanych użytkowników, którzy chcą być niezależni od naszych serwerów: flow działa bez zmian z [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) w trybie lokalnym (`HA_DISCOVERY_PROFILE=addon`). Urządzenia komunikują się wtedy bezpośrednio z Twoim serwerem domowym, całkowicie bez chmury.

## Licencja

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; jest zastrzeżonym znakiem towarowym S&uuml;dwind / Ambientika. Zgłoszono do opatentowania.*
