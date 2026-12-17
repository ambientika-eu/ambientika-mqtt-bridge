🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · **PT** · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — o AI Neural Control System com patente pendente (proteção ativa contra o radão e ventilação controlada pelo ponto de orvalho).

# homebridge-ambientika

**Apple Home para os aparelhos de ventilação Ambientika**

Este plugin para [Homebridge](https://homebridge.io) leva o Ambientika SMART e OFFICE para a app Casa da Apple. Funciona em conjunto com a [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): a bridge lê e comanda as unidades, o plugin mostra-as no HomeKit.

## O que aparece na app Casa

Cada unidade da sua conta Ambientika aparece sozinha, como purificador de ar com o nome da divisão:

| Na app Casa | Função |
|---|---|
| Ligado / Desligado | Desligado é o modo Off. Ligado regressa ao último modo, a Smart quando não existe nenhum. |
| Automático / Manual | Automático é o modo SMART: a unidade regula-se sozinha com os seus sensores. Manual é a recuperação de calor na velocidade escolhida. |
| Velocidade do ventilador | Baixa, média, alta (33 / 66 / 100 %). Ao escolher uma velocidade passa-se para a recuperação de calor manual, porque no modo SMART a unidade escolhe a velocidade sozinha. |
| Humidade, temperatura, qualidade do ar | Os valores dos sensores da unidade. |
| Filtro | Indica quando é necessária a manutenção dos filtros. |
| NeuraCell-X® | Um acessório próprio com dois sensores: proteção contra o radão ativa, ventilação em pausa pelo controlo do ponto de orvalho. |

**Unidades acopladas:** um Slave funciona com o Master da sua zona. O que definir no mosaico de um Slave é enviado ao seu Master.

**Sem resposta:** aparece enquanto uma unidade ou a bridge estiver offline, em vez de valores que já não são verdadeiros.

## Requisitos

1. As unidades estão **configuradas na app Ambientika** e funcionam nela.
2. [Homebridge](https://homebridge.io) 1.6 ou mais recente, também 2.x.
3. A [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) e um broker MQTT estão a funcionar.

## Instalação

1. Abra a interface do Homebridge e vá a **Plugins**.
2. Procure **homebridge-ambientika** e instale-o.
3. Nas definições do plugin, introduza o endereço do seu broker MQTT, com utilizador e palavra-passe se o broker os pedir.
4. Reinicie o Homebridge. As unidades aparecem na app Casa.

Sem a interface: instale o plugin com npm e acrescente a plataforma a `config.json`:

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

| Opção | Predefinição | Significado |
|---|---|---|
| `mqttHost` | `localhost` | Nome do anfitrião ou endereço IP do broker MQTT |
| `mqttPort` | `1883` | Porta do broker MQTT |
| `mqttUsername`, `mqttPassword` | | Dados de acesso do broker MQTT; vazio se permitir acesso sem eles |
| `topicPrefix` | `ambientika` | Prefixo dos topics da bridge; altere apenas se o alterou na bridge |
| `discoveryPrefix` | `homeassistant` | É aqui que o plugin lê o nome da divisão das unidades novas (prefixo discovery da bridge) |

## Siri

A Siri entende os comandos habituais nas línguas que suporta, por exemplo em inglês:

- "Hey Siri, turn off the ventilation."
- "Hey Siri, what is the humidity in the bedroom?"

## Google Home e Amazon Alexa

Para o Google Home e a Amazon Alexa, use o [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): aí estão disponíveis o ventilador com as suas velocidades e os sensores. As extensões do Homebridge para Google e Alexa transmitem apenas uma parte de um purificador de ar: `homebridge-alexa` ligar/desligar e a temperatura, `homebridge-gsh` a temperatura e a humidade.

## Com ou sem cloud

A Ambientika MQTT Bridge lê e comanda as unidades através da cloud da Ambientika e precisa, por isso, de Internet.

Para utilizadores avançados que queiram ser independentes dos nossos servidores: o plugin funciona sem alterações com a [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) em modo local (`HA_DISCOVERY_PROFILE=addon`). As unidades comunicam então diretamente com o seu servidor doméstico, totalmente sem cloud. Em modo local, use o mosaico do Master numa zona acoplada.

## Resolução de problemas

| Problema | Solução |
|---|---|
| Não aparece nenhuma unidade | Verifique o endereço e os dados de acesso do broker MQTT nas definições do plugin, e se a bridge está a funcionar. O registo do Homebridge mostra `Connected to MQTT broker`. |
| Uma unidade mostra «Sem resposta» | A unidade ou a bridge está offline. Verifique a unidade na app Ambientika e o registo da bridge. |
| Uma unidade chama-se `Ambientika <serial>` | O nome da divisão não estava disponível quando a unidade foi adicionada. Mude o nome na app Casa. |

## Licença

MIT

*NeuraCell-X&reg; é uma marca registada da S&uuml;dwind / Ambientika. Patente pendente.*
