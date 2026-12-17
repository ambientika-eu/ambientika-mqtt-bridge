🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · **PT** · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; o AI Neural Control System com patente pendente (proteção ativa contra o radão e ventilação controlada pelo ponto de orvalho).

# Ambientika – Guia para Loxone

Este guia explica como ligar o Ambientika SMART e OFFICE a um **Miniserver Loxone** com a [Ambientika MQTT Bridge](../../README.md) e o plugin MQTT do Loxone Config.

## O caminho rápido: modelos prontos

O [Ambientika Gateway](../../gateway/README.md) gera os modelos para o Loxone Config para as suas unidades: entradas virtuais HTTP para todos os valores e saídas virtuais para todos os comandos, com o endereço já preenchido. Importa dois ficheiros por unidade. Funciona com qualquer Miniserver, também sem o plugin MQTT e sem o seu limite de 16 subscrições.

Inicie-o com `docker compose --profile gateway up -d --build`, abra `http://<server>:8099` e descarregue aí os modelos. O resto deste guia descreve a configuração manual com o plugin MQTT.

## Estrutura

```
Unidades Ambientika (Wi-Fi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / servidor doméstico, sempre ligado)
        |
        v
MQTT broker             (p. ex. Mosquitto, pode funcionar no mesmo computador)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

A bridge lê e comanda as unidades através da cloud da Ambientika e precisa, por isso, de Internet. Não são necessários cabos até às unidades. Também funciona totalmente sem cloud, ver [Sem cloud](#local).

## Requisitos

1. As unidades estão **configuradas na app Ambientika** e funcionam nela.
2. A **Ambientika MQTT Bridge** e um **broker MQTT** estão a funcionar, ver «Quick Start» no [guia principal](../../README.md). O ficheiro compose inicia ambos.
3. Um **Miniserver Loxone que suporte o plugin MQTT**. O Miniserver Gen. 1 não o suporta, ver a [documentação da Loxone](https://www.loxone.com/enen/kb/mqtt/).
4. Uma versão do **Loxone Config** que inclua o plugin MQTT.

O plugin liga-se a um só broker e permite **16 subscriptions e 16 publishes** por Miniserver. Basta uma subscription por unidade, porque todos os valores chegam numa única mensagem.

### Número de série

Em todos os topics, substitua `<serial>` pelo número de série da sua unidade. Ao iniciar, a bridge escreve os números de série no registo (`docker compose logs ambientika-bridge`). `ambientika` é o prefixo predefinido (`MQTT_TOPIC_PREFIX`).

### Unidades acopladas

As unidades de uma zona funcionam em conjunto com o seu **Master**. Em cada zona, subscreva o Master e envie os comandos apenas ao Master; os Slaves seguem-no.

---

## Passo 1: adicionar o plugin MQTT

1. Abra o **Loxone Config** e ligue-se ao Miniserver.
2. Adicione o plugin **MQTT** nos periféricos de rede (**Network Periphery**).
3. Introduza as definições:

| Definição | Valor |
|---------|-------|
| Broker address | endereço IP do seu broker MQTT, p. ex. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | um nome que nenhum outro cliente MQTT utilize, p. ex. `loxone-miniserver` |
| Username / Password | conforme definido no broker; vazio se este permitir acesso anónimo |

4. Guarde no Miniserver e verifique o **Onlinestatus** do plugin.

---

## Passo 2: receber os valores

Crie no plugin uma **Subscription** para cada unidade (numa zona: o Master):

| Objeto | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Fornece um texto como este (abreviado):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Números: bloco Command Recognition

Ligue a subscription à entrada de texto **T** de um bloco **Command Recognition** (reconhecimento de comandos), um bloco por valor. Introduza este padrão nas propriedades:

| Valor | Command Recognition | Resultado |
|-------|---------------------|--------|
| Temperatura | `\i"temperature": \i\v` | °C |
| Humidade | `\i"humidity": \i\v` | % |
| Modo de funcionamento | `\i"operating_mode_num": \i\v` | 0 - 11, ver a tabela no passo 3 |
| Velocidade do ventilador | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Qualidade do ar | `\i"air_quality_num": \i\v` | 4 = muito boa, 3 = boa, 2 = média, 1 = fraca, 0 = má |
| Filtro | `\i"filter_status_num": \i\v` | 0 = bom, 1 = médio, 2 = sujo (manutenção do filtro necessária) |

Mantenha as aspas, os dois pontos e o espaço a seguir exatamente como indicado.

Um campo é `null` enquanto não houver um número, por exemplo `fan_speed_num` quando a unidade funciona na sua própria velocidade noturna.

### 2.2 - Valores sim/não: bloco Status

O Command Recognition lê números, não `true` nem `false`. Nesse caso, ligue a subscription a uma entrada do bloco **Status** e utilize o operador `*=` (contém):

| Condição | Valor de estado |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| caso contrário | 0 |

A saída **Val** é 1 enquanto o alarme de humidade estiver ativo. Funciona com qualquer texto da mensagem, p. ex. `"fan_speed": "Night"`.

### 2.3 - A bridge está a funcionar? (opcional)

| Objeto | Topic | Texto |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Avalie o texto com um bloco Status (I1 `==` `online`).

---

## Passo 3: enviar comandos

Crie no plugin um **Publish** para cada comando:

| Comando | Topic | Textos aceites |
|--------|-------|----------------|
| Modo de funcionamento | `ambientika/<serial>/set/operating_mode` | ver a tabela abaixo |
| Velocidade do ventilador | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Limiar de humidade | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Sensor crepuscular | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Reposição do filtro | `ambientika/<serial>/set/reset_filter` | qualquer texto, p. ex. `1` |

O texto é enviado tal como está, sem aspas. Respeite maiúsculas e minúsculas.

Em `Smart` e `Auto` a unidade escolhe a velocidade sozinha. Para definir a velocidade a partir do Loxone, utilize-a em conjunto com `ManualHeatRecovery`.

### Modos de funcionamento

| `operating_mode_num` | Texto a enviar | Significado |
|---|---|---|
| 0 | `Smart` | Modo SMART, a unidade regula-se sozinha com os seus sensores (recomendado) |
| 1 | `Auto` | Automático |
| 2 | `ManualHeatRecovery` | Recuperação de calor na velocidade escolhida |
| 3 | `Night` | Modo noturno |
| 4 | `AwayHome` | Fora de casa |
| 5 | `Surveillance` | Vigilância |
| 6 | `TimedExpulsion` | Extração durante 20 minutos, depois regresso ao modo anterior |
| 7 | `Expulsion` | Extração contínua |
| 8 | `Intake` | Insuflação contínua |
| 9 | `MasterSlaveFlow` | Fluxo de ar constante do Master para o Slave |
| 10 | `SlaveMasterFlow` | Fluxo de ar constante do Slave para o Master |
| 11 | `Off` | Desligado |

### Do número ao texto: bloco Status

Os blocos Loxone trabalham normalmente com números e a bridge espera um texto. O bloco **Status** traduz: ligue a sua saída de texto **Txt** ao Publish. Exemplo com um bloco **Radio Buttons** para a app:

| Condição | Texto de estado |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Vários valores num comando

O modo e a velocidade também podem ser enviados em conjunto, como objeto JSON para o topic `ambientika/<serial>/set`. Basta um único Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Passo 4: exemplos

No modo SMART as unidades regulam-se sozinhas. O Loxone é mais útil para aquilo que as unidades não podem saber.

**Extração na casa de banho ao premir um botão**

    [Botão de pressão] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

A unidade extrai o ar durante 20 minutos e depois regressa sozinha ao modo anterior.

**Noite e dia**

    [Noite] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Dia] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Manutenção do filtro como notificação**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Notificação]

Não ligue os valores recebidos diretamente a um Publish da mesma unidade, caso contrário o Loxone substitui as alterações feitas na app ou com o comando à distância.

---

<a id="local"></a>
## Sem cloud (para utilizadores avançados)

Tudo o que está neste guia também funciona **totalmente sem a cloud da Ambientika**, independentemente dos nossos servidores: com a [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) em modo local. As unidades comunicam então diretamente com o seu servidor doméstico.

1. Configure as unidades uma vez na app Ambientika, com zonas, Master e Slave.
2. Na pasta da Local App, crie o ficheiro `.env` a partir de `env.local.example.txt` e acrescente esta linha: `HA_DISCOVERY_PROFILE=addon`
3. Pare a MQTT Bridge e inicie em seu lugar a Local App em modo local: `docker compose -f docker-compose.local.yml up -d --build`
4. Redirecione as unidades para o seu servidor doméstico, como descrito aqui: [Modo local sem servidor](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.pt.md)

A bridge local utiliza então os mesmos topics, valores e comandos deste guia. Há três diferenças:

- Envie o modo e a velocidade em separado; o comando JSON combinado não está disponível.
- O estado do NeuraCell-X&reg; encontra-se neste topic, sem o campo `override_active`: `ambientika/neuracell/addon_state`
- As unidades não recebem dados meteorológicos do servidor.

---

## NeuraCell-X&reg;

Com um medidor de radão Ambientika ou com o controlo do ponto de orvalho (Taupunktsteuerung), o NeuraCell-X&reg; (patente pendente) publica o seu estado em JSON. Crie uma **Subscription** com o topic `ambientika/neuracell/state`:

| Valor | Bloco | Padrão ou condição |
|-------|-------|----------------------|
| Proteção contra o radão ativa | Status | I1 `*=` `"radon_protection": true` |
| Ventilação em pausa, ar demasiado húmido | Status | I1 `*=` `"dewpoint_block": true` |
| Alguma proteção ativa | Status | I1 `*=` `"override_active": true` |
| Nível de radão em Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Ponto de orvalho interior em °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Ponto de orvalho exterior em °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Enquanto a proteção contra o radão está ativa, o NeuraCell-X&reg; regula os ventiladores de modo a criar uma zona de sobrepressão na divisão. Os modos enviados durante este período são aplicados quando a proteção termina (a extração de 20 minutos não é recuperada).

*NeuraCell-X&reg; é uma marca registada da S&uuml;dwind / Ambientika. Patente pendente.*

---

## Convém saber

- **Atraso:** a bridge lê as unidades a cada 30 segundos (`POLL_INTERVAL`) e o Loxone avalia uma subscription, no máximo, a cada 2 segundos. Uma alteração feita na app aparece, por isso, no Loxone pouco depois.
- **Comandos sem retain:** o broker voltaria a entregar um comando guardado em cada arranque da bridge. Deixe *retain* desativado para os topics em `/set`.
- **Os nomes no Loxone Config** podem variar ligeiramente consoante a versão e o idioma.

## Resolução de problemas

| Problema | Solução |
|---------|----------|
| O plugin não está online | Verifique o endereço IP, a porta, o utilizador e a palavra-passe do broker; o Client ID tem de ser único |
| A subscription fica vazia | Compare o número de série do topic com o registo da bridge; verifique se a bridge está a funcionar |
| O texto chega, mas o Command Recognition mostra 0 | Compare o padrão com a tabela, incluindo o espaço depois dos dois pontos |
| Um comando não tem efeito | O registo da bridge mostra `Command received` com o texto recebido. Se a linha faltar, verifique o topic; se for seguida de `Invalid value`, verifique a ortografia |
| Uma unidade acoplada não segue | Envie o comando ao Master da zona |

Para ver o que a bridge publica, independentemente do Loxone:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Todos os topics, valores e definições: [guia principal](../../README.md#mqtt-topics) (em inglês)
