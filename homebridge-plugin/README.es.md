🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · [FR](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.fr.md) · **ES** · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — el AI Neural Control System con patente en trámite (protección activa contra el radón y ventilación controlada por el punto de rocío).

# homebridge-ambientika

**Apple Home para los equipos de ventilación Ambientika**

Este plugin de [Homebridge](https://homebridge.io) lleva Ambientika SMART y OFFICE a la app Casa de Apple. Funciona junto con la [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme): la bridge lee y controla los equipos, el plugin los muestra en HomeKit.

## Qué aparece en la app Casa

Cada equipo de su cuenta Ambientika aparece por sí solo, como purificador de aire con el nombre de su habitación:

| En la app Casa | Función |
|---|---|
| Encendido / Apagado | Apagado es el modo Off. Encendido vuelve al último modo, a Smart si no hay ninguno. |
| Automático / Manual | Automático es el modo SMART: el equipo se regula solo con sus sensores. Manual es la recuperación de calor a la velocidad elegida. |
| Velocidad del ventilador | Baja, media, alta (33 / 66 / 100 %). Al elegir una velocidad se pasa a recuperación de calor manual, porque en modo SMART el equipo elige la velocidad por sí mismo. |
| Humedad, temperatura, calidad del aire | Los valores de los sensores del equipo. |
| Filtro | Indica cuándo toca el mantenimiento de los filtros. |
| NeuraCell-X® | Un accesorio propio con dos sensores: protección contra el radón activa, ventilación en pausa por el control del punto de rocío. |

**Equipos acoplados:** un Slave funciona con el Master de su zona. Lo que ajuste en el mosaico de un Slave se envía a su Master.

**Sin respuesta:** aparece mientras un equipo o la bridge están desconectados, en lugar de valores que ya no son ciertos.

## Requisitos

1. Los equipos están **configurados en la app Ambientika** y funcionan allí.
2. [Homebridge](https://homebridge.io) 1.6 o posterior, también 2.x.
3. La [Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) y un bróker MQTT están en marcha.

## Instalación

1. Abra la interfaz de Homebridge y vaya a **Plugins**.
2. Busque **homebridge-ambientika** e instálelo.
3. En los ajustes del plugin, introduzca la dirección de su bróker MQTT, con usuario y contraseña si el bróker los pide.
4. Reinicie Homebridge. Los equipos aparecen en la app Casa.

Sin la interfaz: instale el plugin con npm y añada la plataforma a `config.json`:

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

| Opción | Por defecto | Significado |
|---|---|---|
| `mqttHost` | `localhost` | Nombre de host o dirección IP del bróker MQTT |
| `mqttPort` | `1883` | Puerto del bróker MQTT |
| `mqttUsername`, `mqttPassword` | | Credenciales del bróker MQTT; vacío si permite el acceso sin ellas |
| `topicPrefix` | `ambientika` | Prefijo de los topics de la bridge; cámbielo solo si lo cambió allí |
| `discoveryPrefix` | `homeassistant` | De aquí lee el plugin el nombre de habitación de los equipos nuevos (prefijo discovery de la bridge) |

## Siri

Siri entiende las órdenes habituales, por ejemplo:

- «Oye Siri, apaga la ventilación.»
- «Oye Siri, ¿qué humedad hay en el dormitorio?»

## Google Home y Amazon Alexa

Para Google Home y Amazon Alexa use [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter): allí están disponibles el ventilador con sus velocidades y los sensores. Las extensiones de Homebridge para Google y Alexa solo transmiten una parte de un purificador de aire: `homebridge-alexa` encendido/apagado y la temperatura, `homebridge-gsh` la temperatura y la humedad.

## Con o sin nube

La Ambientika MQTT Bridge lee y controla los equipos a través de la nube de Ambientika, por lo que necesita internet.

Para los usuarios avanzados que quieran ser independientes de nuestros servidores: el plugin funciona sin cambios con la [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) en modo local (`HA_DISCOVERY_PROFILE=addon`). Los equipos se comunican entonces directamente con su servidor doméstico, completamente sin nube. En modo local, use el mosaico del Master para una zona acoplada.

## Solución de problemas

| Problema | Solución |
|---|---|
| No aparece ningún equipo | Compruebe la dirección y las credenciales del bróker MQTT en los ajustes del plugin, y que la bridge esté en marcha. El registro de Homebridge muestra `Connected to MQTT broker`. |
| Un equipo muestra «Sin respuesta» | El equipo o la bridge están desconectados. Compruebe el equipo en la app Ambientika y el registro de la bridge. |
| Un equipo se llama `Ambientika <serial>` | El nombre de la habitación no estaba disponible cuando se añadió el equipo. Cámbiele el nombre en la app Casa. |

## Licencia

MIT

*NeuraCell-X&reg; es una marca registrada de S&uuml;dwind / Ambientika. Patente en trámite.*
