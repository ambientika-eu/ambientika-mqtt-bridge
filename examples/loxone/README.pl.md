🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · **PL** · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; zgłoszony do opatentowania AI Neural Control System (aktywna ochrona przed radonem i sterowanie wentylacją według punktu rosy).

# Ambientika – Instrukcja dla Loxone

Ta instrukcja wyjaśnia, jak połączyć Ambientika SMART i OFFICE z **Miniserverem Loxone** za pomocą [Ambientika MQTT Bridge](../../README.md) i wtyczki MQTT w Loxone Config.

## Szybka droga: gotowe szablony

[Ambientika Gateway](../../gateway/README.md) tworzy szablony dla Loxone Config dla Twoich urządzeń: wirtualne wejścia HTTP dla wszystkich wartości i wirtualne wyjścia dla wszystkich poleceń, z wpisanym już adresem. Importujesz dwa pliki na urządzenie. Działa z każdym Miniserverem, także bez wtyczki MQTT i bez jej limitu 16 subskrypcji.

Uruchom go poleceniem `docker compose --profile gateway up -d --build`, otwórz `http://<server>:8099` i pobierz tam szablony. Dalsza część tej instrukcji opisuje ręczną konfigurację z wtyczką MQTT.

## Budowa

```
Urządzenia Ambientika (Wi-Fi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / serwer domowy, zawsze włączony)
        |
        v
MQTT broker             (np. Mosquitto, może działać na tym samym komputerze)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

Bridge odczytuje urządzenia i steruje nimi przez chmurę Ambientika, dlatego potrzebuje internetu. Przewody do urządzeń nie są potrzebne. Działa to także całkowicie bez chmury, patrz [Bez chmury](#local).

## Wymagania

1. Urządzenia są **skonfigurowane w aplikacji Ambientika** i tam działają.
2. Działają **Ambientika MQTT Bridge** i **broker MQTT**, patrz „Quick Start” w [głównej instrukcji](../../README.md). Plik compose uruchamia oba.
3. **Miniserver Loxone obsługujący wtyczkę MQTT**. Miniserver Gen. 1 jej nie obsługuje, patrz [dokumentacja Loxone](https://www.loxone.com/enen/kb/mqtt/).
4. Wersja **Loxone Config** zawierająca wtyczkę MQTT.

Wtyczka łączy się z jednym brokerem i pozwala na **16 subskrypcji i 16 publikacji** na Miniserver. Wystarczy jedna subskrypcja na urządzenie, ponieważ wszystkie wartości przychodzą w jednej wiadomości.

### Numer seryjny

We wszystkich topicach zastąp `<serial>` numerem seryjnym urządzenia. Przy uruchomieniu bridge zapisuje numery seryjne w dzienniku (`docker compose logs ambientika-bridge`). `ambientika` to domyślny prefiks (`MQTT_TOPIC_PREFIX`).

### Urządzenia sprzężone

Urządzenia jednej strefy pracują razem ze swoim urządzeniem **Master**. Dla strefy subskrybuj Mastera i wysyłaj polecenia tylko do niego; urządzenia Slave podążają za nim.

---

## Krok 1: dodanie wtyczki MQTT

1. Otwórz **Loxone Config** i połącz się z Miniserverem.
2. Dodaj wtyczkę **MQTT** w urządzeniach sieciowych (**Network Periphery**).
3. Wpisz ustawienia:

| Ustawienie | Wartość |
|---------|-------|
| Broker address | adres IP brokera MQTT, np. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | nazwa, której nie używa żaden inny klient MQTT, np. `loxone-miniserver` |
| Username / Password | zgodnie z ustawieniami brokera; puste, jeśli zezwala on na dostęp anonimowy |

4. Zapisz w Miniserverze i sprawdź **Onlinestatus** wtyczki.

---

## Krok 2: odbieranie wartości

Utwórz we wtyczce jedną subskrypcję (**Subscription**) dla każdego urządzenia (dla strefy: dla Mastera):

| Obiekt | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Dostarcza ona tekst podobny do tego (skrócony):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Liczby: blok Command Recognition

Połącz subskrypcję z wejściem tekstowym **T** bloku **Command Recognition** (rozpoznawanie poleceń), jeden blok na wartość. We właściwościach wpisz ten wzorzec:

| Wartość | Command Recognition | Wynik |
|-------|---------------------|--------|
| Temperatura | `\i"temperature": \i\v` | °C |
| Wilgotność | `\i"humidity": \i\v` | % |
| Tryb pracy | `\i"operating_mode_num": \i\v` | 0 - 11, patrz tabela w kroku 3 |
| Bieg wentylatora | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Jakość powietrza | `\i"air_quality_num": \i\v` | 4 = bardzo dobra, 3 = dobra, 2 = średnia, 1 = słaba, 0 = zła |
| Filtr | `\i"filter_status_num": \i\v` | 0 = dobry, 1 = średni, 2 = zabrudzony (konieczna konserwacja filtra) |

Cudzysłowy, dwukropek i następującą po nim spację przepisz dokładnie tak, jak pokazano.

Pole ma wartość `null`, dopóki nie ma dla niego liczby, na przykład `fan_speed_num`, gdy urządzenie pracuje na własnym biegu nocnym.

### 2.2 - Wartości tak/nie: blok Status

Command Recognition odczytuje liczby, a nie `true` i `false`. W takim przypadku połącz subskrypcję z wejściem bloku **Status** i użyj operatora `*=` (zawiera):

| Warunek | Wartość statusu |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| w przeciwnym razie | 0 |

Wyjście **Val** ma wtedy wartość 1, dopóki alarm wilgotności jest aktywny. Działa to z każdym tekstem w wiadomości, np. `"fan_speed": "Night"`.

### 2.3 - Czy bridge działa? (opcjonalnie)

| Obiekt | Topic | Tekst |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Oceń tekst za pomocą bloku Status (I1 `==` `online`).

---

## Krok 3: wysyłanie poleceń

Utwórz we wtyczce **Publish** dla każdego polecenia:

| Polecenie | Topic | Dozwolone teksty |
|--------|-------|----------------|
| Tryb pracy | `ambientika/<serial>/set/operating_mode` | patrz tabela poniżej |
| Bieg wentylatora | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Próg wilgotności | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Czujnik zmierzchu | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Reset filtra | `ambientika/<serial>/set/reset_filter` | dowolny tekst, np. `1` |

Tekst jest wysyłany bez zmian i bez cudzysłowów. Wielkość liter ma znaczenie.

W trybach `Smart` i `Auto` urządzenie samo wybiera bieg. Aby ustawić bieg z Loxone, użyj go razem z `ManualHeatRecovery`.

### Tryby pracy

| `operating_mode_num` | Wysyłany tekst | Znaczenie |
|---|---|---|
| 0 | `Smart` | Tryb SMART, urządzenie reguluje się samo za pomocą czujników (zalecany) |
| 1 | `Auto` | Tryb automatyczny |
| 2 | `ManualHeatRecovery` | Odzysk ciepła na wybranym biegu |
| 3 | `Night` | Tryb nocny |
| 4 | `AwayHome` | Poza domem |
| 5 | `Surveillance` | Nadzór |
| 6 | `TimedExpulsion` | Wywiew przez 20 minut, potem powrót do poprzedniego trybu |
| 7 | `Expulsion` | Ciągły wywiew |
| 8 | `Intake` | Ciągły nawiew |
| 9 | `MasterSlaveFlow` | Stały przepływ powietrza od Mastera do Slave |
| 10 | `SlaveMasterFlow` | Stały przepływ powietrza od Slave do Mastera |
| 11 | `Off` | Wyłączone |

### Od liczby do tekstu: blok Status

Bloki Loxone pracują zwykle z liczbami, a bridge oczekuje tekstu. Tłumaczy to blok **Status**: połącz jego wyjście tekstowe **Txt** z Publish. Przykład z blokiem **Radio Buttons** dla aplikacji:

| Warunek | Tekst statusu |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Kilka wartości w jednym poleceniu

Tryb i bieg można też wysłać razem, jako obiekt JSON na topic `ambientika/<serial>/set`. Wystarczy do tego jeden Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Krok 4: przykłady

W trybie SMART urządzenia regulują się same. Loxone przydaje się najbardziej tam, gdzie wie coś, czego urządzenia wiedzieć nie mogą.

**Wywiew w łazience po naciśnięciu przycisku**

    [Przycisk] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

Urządzenie usuwa powietrze przez 20 minut, a potem samo wraca do poprzedniego trybu.

**Noc i dzień**

    [Noc] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Dzień] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Konserwacja filtra jako powiadomienie**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Powiadomienie]

Nie łącz odebranych wartości bezpośrednio z Publish tego samego urządzenia, w przeciwnym razie Loxone nadpisze zmiany wprowadzone w aplikacji lub pilotem.

---

<a id="local"></a>
## Bez chmury (dla zaawansowanych)

Wszystko z tej instrukcji działa także **całkowicie bez chmury Ambientika**, niezależnie od naszych serwerów: z [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) w trybie lokalnym. Urządzenia komunikują się wtedy bezpośrednio z Twoim serwerem domowym.

1. Skonfiguruj urządzenia raz w aplikacji Ambientika, razem ze strefami, Masterem i Slave.
2. W folderze Local App utwórz plik `.env` na podstawie `env.local.example.txt` i dodaj ten wiersz: `HA_DISCOVERY_PROFILE=addon`
3. Zatrzymaj MQTT Bridge i uruchom zamiast niej Local App w trybie lokalnym: `docker compose -f docker-compose.local.yml up -d --build`
4. Przekieruj urządzenia na serwer domowy, jak opisano tutaj: [Tryb lokalny bez serwera](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.pl.md)

Lokalny bridge używa wtedy tych samych topiców, wartości i poleceń co w tej instrukcji. Są trzy różnice:

- Tryb i bieg wysyłaj osobno; wspólne polecenie JSON nie jest dostępne.
- Status NeuraCell-X&reg; znajduje się w tym topicu, bez pola `override_active`: `ambientika/neuracell/addon_state`
- Urządzenia nie otrzymują danych pogodowych z serwera.

---

## NeuraCell-X&reg;

Z miernikiem radonu Ambientika lub sterowaniem według punktu rosy (Taupunktsteuerung) NeuraCell-X&reg; (zgłoszony do opatentowania) publikuje swój status jako JSON. Utwórz **Subscription** z topikiem `ambientika/neuracell/state`:

| Wartość | Blok | Wzorzec lub warunek |
|-------|-------|----------------------|
| Ochrona przed radonem aktywna | Status | I1 `*=` `"radon_protection": true` |
| Wentylacja wstrzymana, powietrze zbyt wilgotne | Status | I1 `*=` `"dewpoint_block": true` |
| Dowolna ochrona aktywna | Status | I1 `*=` `"override_active": true` |
| Stężenie radonu w Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Punkt rosy wewnątrz w °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Punkt rosy na zewnątrz w °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Gdy ochrona przed radonem jest aktywna, NeuraCell-X&reg; steruje wentylatorami tak, aby w pomieszczeniu powstała strefa nadciśnienia. Tryby wysłane w tym czasie zostaną zastosowane po zakończeniu ochrony (20-minutowy wywiew nie jest nadrabiany).

*NeuraCell-X&reg; jest zastrzeżonym znakiem towarowym S&uuml;dwind / Ambientika. Zgłoszono do opatentowania.*

---

## Warto wiedzieć

- **Opóźnienie:** bridge odczytuje urządzenia co 30 sekund (`POLL_INTERVAL`), a Loxone przetwarza subskrypcję najwyżej co 2 sekundy. Zmiana wprowadzona w aplikacji pojawia się więc w Loxone po krótkiej chwili.
- **Polecenia bez retain:** broker dostarczałby zapisane polecenie ponownie przy każdym uruchomieniu bridge'a. Pozostaw *retain* wyłączone dla topiców pod `/set`.
- **Nazwy w Loxone Config** mogą się nieco różnić w zależności od wersji i języka.

## Rozwiązywanie problemów

| Problem | Rozwiązanie |
|---------|----------|
| Wtyczka nie jest online | Sprawdź adres IP, port, nazwę użytkownika i hasło brokera; Client ID może wystąpić tylko raz |
| Subskrypcja pozostaje pusta | Porównaj numer seryjny w topicu z dziennikiem bridge'a; sprawdź, czy bridge działa |
| Tekst przychodzi, ale Command Recognition pokazuje 0 | Porównaj wzorzec z tabelą, także spację po dwukropku |
| Polecenie nie działa | W dzienniku bridge'a widać `Command received` z otrzymanym tekstem. Jeśli brakuje tego wiersza, sprawdź topic; jeśli następuje po nim `Invalid value`, sprawdź pisownię |
| Sprzężone urządzenie nie reaguje | Wyślij polecenie do Mastera strefy |

Aby zobaczyć, co publikuje bridge, niezależnie od Loxone:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Wszystkie topiki, wartości i ustawienia: [główna instrukcja](../../README.md#mqtt-topics) (po angielsku)
