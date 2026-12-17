🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · **PT** · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; o AI Neural Control System com patente pendente (proteção ativa contra o radão e ventilação controlada pelo ponto de orvalho).

# Ambientika – Flow para Node-RED

Esta pasta contém um flow Node-RED para importar. Mostra os valores das suas unidades Ambientika e comanda-as através da [Ambientika MQTT Bridge](../../README.md).

## Requisitos

1. As unidades estão **configuradas na app Ambientika** e funcionam nela.
2. A **Ambientika MQTT Bridge** e um **broker MQTT** estão a funcionar, ver «Quick Start» no [guia principal](../../README.md). O ficheiro compose inicia ambos.
3. O **Node-RED** está instalado (autónomo, como add-on do Home Assistant ou num Raspberry Pi).

## Importar o flow

1. Abra o Node-RED no browser (normalmente `http://localhost:1880`).
2. Menu em cima à direita → **Import**.
3. Escolha o ficheiro [`ambientika-flow.json`](ambientika-flow.json) ou cole o seu conteúdo.
4. Faça duplo clique no nó **Local MQTT Broker** e introduza o endereço do seu broker, com os dados de acesso se os tiver.
5. Clique em **Deploy**.

## O que o flow contém

| Parte | Função |
|---|---|
| Valores das unidades | Lê `ambientika/+/state` e mostra modo, velocidade, temperatura, humidade, qualidade do ar e filtro de cada unidade na barra lateral de depuração. |
| Que unidade os botões comandam | O primeiro Master que se apresentar. Para escolher outra unidade, introduza o número de série no nó **Use this unit** e prima o seu botão. Numa zona acoplada, escolha o Master. |
| Modo de funcionamento | Botões para Smart (recomendado), Auto, Noite, extração durante 20 minutos e Desligado. |
| Velocidade do ventilador | Low, Medium, High. Enviada juntamente com a recuperação de calor manual, porque em Smart e Auto a unidade escolhe a velocidade sozinha. |
| Limiar de humidade | Dry, Normal, Moist: o limiar do sensor de humidade da unidade. |
| Horário | Exemplo: modo noturno às 22:00, modo Smart às 07:00. Altere as horas nos dois nós inject. |
| Manutenção dos filtros | Uma notificação quando a manutenção dos filtros de uma unidade se torna necessária. |
| Offline | Uma notificação quando uma unidade ou a bridge fica offline, e quando regressa. |
| NeuraCell-X&reg; | Estado da proteção contra o radão e do controlo do ponto de orvalho, com um alerta quando um deles começa. |

## Topics MQTT que o flow utiliza

| Topic | Sentido | Conteúdo |
|---|---|---|
| `ambientika/<serial>/state` | entrada | todos os valores de uma unidade (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | entrada | `online` / `offline` |
| `ambientika/neuracell/state` | entrada | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | saída | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | saída | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | saída | `Dry`, `Normal`, `Moist` |

Todos os topics, valores e definições: [guia principal](../../README.md#mqtt-topics) (em inglês)

## Notificações no telemóvel

As notificações terminam num nó de depuração. Ligue a sua saída a um nó para Telegram, Pushover ou e-mail (por exemplo `node-red-contrib-telegrambot`) para as receber no telemóvel.

## Com ou sem cloud

A Ambientika MQTT Bridge lê e comanda as unidades através da cloud da Ambientika e precisa, por isso, de Internet.

Para utilizadores avançados que queiram ser independentes dos nossos servidores: o flow funciona sem alterações com a [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) em modo local (`HA_DISCOVERY_PROFILE=addon`). As unidades comunicam então diretamente com o seu servidor doméstico, totalmente sem cloud.

## Licença

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; é uma marca registada da S&uuml;dwind / Ambientika. Patente pendente.*
