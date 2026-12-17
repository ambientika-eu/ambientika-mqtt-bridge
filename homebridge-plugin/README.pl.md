🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · **PL** · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — zgłoszony do opatentowania AI Neural Control System (aktywna ochrona przed radonem i sterowanie wentylacją według punktu rosy).

# homebridge-ambientika

**Apple Home dla urządzeń wentylacyjnych Ambientika**

Ta wtyczka [Homebridge](https://homebridge.io) wprowadza Ambientika SMART i OFFICE do aplikacji Dom firmy Apple. Działa razem z [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): bridge odczytuje urządzenia i steruje nimi, a wtyczka pokazuje je w HomeKit.

## Co pojawia się w aplikacji Dom

Każde urządzenie z Twojego konta Ambientika pojawia się samo, jako oczyszczacz powietrza z nazwą pomieszczenia:

| W aplikacji Dom | Działanie |
|---|---|
| Włączone / Wyłączone | Wyłączone to tryb Off. Włączenie przywraca ostatni tryb, a gdy go nie ma, tryb Smart. |
| Automatycznie / Ręcznie | Automatycznie to tryb SMART: urządzenie reguluje się samo za pomocą czujników. Ręcznie to odzysk ciepła na wybranym biegu. |
| Bieg wentylatora | Niski, średni, wysoki (33 / 66 / 100 %). Wybór biegu przełącza na ręczny odzysk ciepła, ponieważ w trybie SMART urządzenie samo wybiera bieg. |
| Wilgotność, temperatura, jakość powietrza | Wartości czujników urządzenia. |
| Filtr | Pokazuje, kiedy konieczna jest konserwacja filtrów. |
| NeuraCell-X® | Osobne akcesorium z dwoma czujnikami: aktywna ochrona przed radonem, wentylacja wstrzymana przez sterowanie według punktu rosy. |

**Urządzenia sprzężone:** Slave pracuje z Masterem swojej strefy. To, co ustawisz na kafelku urządzenia Slave, trafia do jego Mastera.

**Brak odpowiedzi:** widoczne, dopóki urządzenie lub bridge jest offline, zamiast wartości, które nie są już prawdziwe.

## Wymagania

1. Urządzenia są **skonfigurowane w aplikacji Ambientika** i tam działają.
2. [Homebridge](https://homebridge.io) 1.6 lub nowszy, także 2.x.
3. Działają [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) i broker MQTT.

## Instalacja

1. Otwórz interfejs Homebridge i przejdź do **Plugins**.
2. Wyszukaj **homebridge-ambientika** i zainstaluj wtyczkę.
3. W ustawieniach wtyczki wpisz adres brokera MQTT oraz nazwę użytkownika i hasło, jeśli broker ich wymaga.
4. Uruchom Homebridge ponownie. Urządzenia pojawią się w aplikacji Dom.

Bez interfejsu: zainstaluj wtyczkę przez npm i dodaj platformę do `config.json`:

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

| Opcja | Domyślnie | Znaczenie |
|---|---|---|
| `mqttHost` | `localhost` | Nazwa hosta lub adres IP brokera MQTT |
| `mqttPort` | `1883` | Port brokera MQTT |
| `mqttUsername`, `mqttPassword` | | Dane logowania brokera MQTT; puste, jeśli zezwala na dostęp bez nich |
| `topicPrefix` | `ambientika` | Prefiks topiców bridge'a; zmieniaj tylko wtedy, gdy został zmieniony w bridge'u |
| `discoveryPrefix` | `homeassistant` | Stąd wtyczka odczytuje nazwy pomieszczeń nowych urządzeń (prefiks discovery bridge'a) |

## Siri

Siri rozumie zwykłe polecenia w językach, które obsługuje, na przykład po angielsku:

- "Hey Siri, turn off the ventilation."
- "Hey Siri, what is the humidity in the bedroom?"

## Google Home i Amazon Alexa

Dla Google Home i Amazon Alexa użyj [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): tam dostępne są wentylator z jego biegami oraz czujniki. Rozszerzenia Homebridge dla Google i Alexy przekazują tylko część oczyszczacza powietrza: `homebridge-alexa` włączanie/wyłączanie i temperaturę, `homebridge-gsh` temperaturę i wilgotność.

## Z chmurą lub bez

Ambientika MQTT Bridge odczytuje urządzenia i steruje nimi przez chmurę Ambientika, dlatego potrzebuje internetu.

Dla zaawansowanych użytkowników, którzy chcą być niezależni od naszych serwerów: wtyczka działa bez zmian z [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) w trybie lokalnym (`HA_DISCOVERY_PROFILE=addon`). Urządzenia komunikują się wtedy bezpośrednio z Twoim serwerem domowym, całkowicie bez chmury. W trybie lokalnym dla sprzężonej strefy używaj kafelka Mastera.

## Rozwiązywanie problemów

| Problem | Rozwiązanie |
|---|---|
| Nie pojawia się żadne urządzenie | Sprawdź adres i dane logowania brokera MQTT w ustawieniach wtyczki oraz to, czy bridge działa. W dzienniku Homebridge widać `Connected to MQTT broker`. |
| Urządzenie pokazuje „Brak odpowiedzi” | Urządzenie lub bridge jest offline. Sprawdź urządzenie w aplikacji Ambientika i dziennik bridge'a. |
| Urządzenie nazywa się `Ambientika <serial>` | Nazwa pomieszczenia nie była dostępna w chwili dodania urządzenia. Zmień nazwę w aplikacji Dom. |

## Licencja

MIT

*NeuraCell-X&reg; jest zastrzeżonym znakiem towarowym S&uuml;dwind / Ambientika. Zgłoszono do opatentowania.*
