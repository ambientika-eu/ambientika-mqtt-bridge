🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · **ES** · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; el AI Neural Control System con patente en trámite (protección activa contra el radón y ventilación controlada por el punto de rocío).

# Ambientika – Flow para Node-RED

Esta carpeta contiene un flow de Node-RED para importar. Muestra los valores de sus equipos Ambientika y los controla a través de la [Ambientika MQTT Bridge](../../README.md).

## Requisitos

1. Los equipos están **configurados en la app Ambientika** y funcionan allí.
2. La **Ambientika MQTT Bridge** y un **bróker MQTT** están en marcha, véase «Quick Start» en la [guía principal](../../README.md). El archivo compose inicia ambos.
3. **Node-RED** está instalado (independiente, como complemento de Home Assistant o en una Raspberry Pi).

## Importar el flow

1. Abra Node-RED en el navegador (normalmente `http://localhost:1880`).
2. Menú arriba a la derecha → **Import**.
3. Elija el archivo [`ambientika-flow.json`](ambientika-flow.json) o pegue su contenido.
4. Haga doble clic en el nodo **Local MQTT Broker** e introduzca la dirección de su bróker, con sus credenciales si las tiene.
5. Haga clic en **Deploy**.

## Qué contiene el flow

| Parte | Función |
|---|---|
| Valores de los equipos | Lee `ambientika/+/state` y muestra modo, velocidad, temperatura, humedad, calidad del aire y filtro de cada equipo en el panel de depuración. |
| Qué equipo controlan los botones | El primer Master que se presenta. Para elegir otro equipo, introduzca su número de serie en el nodo **Use this unit** y pulse su botón. En una zona acoplada, elija el Master. |
| Modo de funcionamiento | Botones para Smart (recomendado), Auto, Noche, extracción durante 20 minutos y Apagado. |
| Velocidad del ventilador | Low, Medium, High. Se envía junto con la recuperación de calor manual, porque en Smart y Auto el equipo elige la velocidad por sí mismo. |
| Umbral de humedad | Dry, Normal, Moist: el umbral del sensor de humedad del equipo. |
| Programación horaria | Ejemplo: modo noche a las 22:00, modo Smart a las 07:00. Cambie las horas en los dos nodos inject. |
| Mantenimiento de los filtros | Una notificación cuando toca el mantenimiento de los filtros de un equipo. |
| Sin conexión | Una notificación cuando un equipo o la bridge se desconectan, y cuando vuelven. |
| NeuraCell-X&reg; | Estado de la protección contra el radón y del control del punto de rocío, con un aviso cuando una de las dos se activa. |

## Topics MQTT que usa el flow

| Topic | Sentido | Contenido |
|---|---|---|
| `ambientika/<serial>/state` | entrada | todos los valores de un equipo (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | entrada | `online` / `offline` |
| `ambientika/neuracell/state` | entrada | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | salida | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | salida | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | salida | `Dry`, `Normal`, `Moist` |

Todos los topics, valores y ajustes: [guía principal](../../README.md#mqtt-topics) (en inglés)

## Notificaciones en el móvil

Las notificaciones terminan en un nodo de depuración. Conecte su salida a un nodo para Telegram, Pushover o correo electrónico (por ejemplo `node-red-contrib-telegrambot`) para recibirlas en el móvil.

## Con o sin nube

La Ambientika MQTT Bridge lee y controla los equipos a través de la nube de Ambientika, por lo que necesita internet.

Para los usuarios avanzados que quieran ser independientes de nuestros servidores: el flow funciona sin cambios con la [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) en modo local (`HA_DISCOVERY_PROFILE=addon`). Los equipos se comunican entonces directamente con su servidor doméstico, completamente sin nube.

## Licencia

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; es una marca registrada de S&uuml;dwind / Ambientika. Patente en trámite.*
