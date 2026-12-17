🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · [FR](README.fr.md) · **ES** · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; el AI Neural Control System con patente en trámite (protección activa contra el radón y ventilación controlada por el punto de rocío).

# Ambientika – Guía para Loxone

Esta guía explica cómo conectar Ambientika SMART y OFFICE a un **Miniserver de Loxone** con la [Ambientika MQTT Bridge](../../README.md) y el plugin MQTT de Loxone Config.

## La vía rápida: plantillas listas

El [Ambientika Gateway](../../gateway/README.md) genera las plantillas para Loxone Config para sus equipos: entradas virtuales HTTP para todos los valores y salidas virtuales para todas las órdenes, con la dirección ya introducida. Usted importa dos archivos por equipo. Funciona con cualquier Miniserver, también sin el plugin MQTT y sin su límite de 16 suscripciones.

Inícielo con `docker compose --profile gateway up -d --build`, abra `http://<server>:8099` y descargue allí las plantillas. El resto de esta guía describe la configuración manual con el plugin MQTT.

## Estructura

```
Equipos Ambientika (wifi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / servidor doméstico, siempre encendido)
        |
        v
MQTT broker             (p. ej. Mosquitto, puede funcionar en el mismo equipo)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

La bridge lee y controla los equipos a través de la nube de Ambientika, por lo que necesita internet. No hacen falta cables hasta los equipos. También funciona completamente sin nube, véase [Sin nube](#local).

## Requisitos

1. Los equipos están **configurados en la app Ambientika** y funcionan allí.
2. La **Ambientika MQTT Bridge** y un **bróker MQTT** están en marcha, véase «Quick Start» en la [guía principal](../../README.md). El archivo compose inicia ambos.
3. Un **Miniserver de Loxone compatible con el plugin MQTT**. El Miniserver Gen. 1 no lo es, véase la [documentación de Loxone](https://www.loxone.com/enen/kb/mqtt/).
4. Una versión de **Loxone Config** que incluya el plugin MQTT.

El plugin se conecta a un solo bróker y permite **16 subscriptions y 16 publishes** por Miniserver. Basta una subscription por equipo, porque todos los valores llegan en un único mensaje.

### Número de serie

En todos los topics, sustituya `<serial>` por el número de serie de su equipo. Al iniciarse, la bridge escribe los números de serie en el registro (`docker compose logs ambientika-bridge`). `ambientika` es el prefijo predeterminado (`MQTT_TOPIC_PREFIX`).

### Equipos acoplados

Los equipos de una zona funcionan junto con su **Master**. En cada zona, suscríbase al Master y envíe los comandos solo al Master; los Slaves lo siguen.

---

## Paso 1: añadir el plugin MQTT

1. Abra **Loxone Config** y conéctese a su Miniserver.
2. Añada el plugin **MQTT** en los periféricos de red (**Network Periphery**).
3. Introduzca los ajustes:

| Ajuste | Valor |
|---------|-------|
| Broker address | dirección IP de su bróker MQTT, p. ej. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | un nombre que no use ningún otro cliente MQTT, p. ej. `loxone-miniserver` |
| Username / Password | según lo configurado en el bróker; vacío si permite el acceso anónimo |

4. Guarde en el Miniserver y compruebe el **Onlinestatus** del plugin.

---

## Paso 2: recibir los valores

Cree bajo el plugin una **Subscription** para cada equipo (en una zona: el Master):

| Objeto | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Entrega un texto como este (abreviado):

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Números: bloque Command Recognition

Conecte la subscription a la entrada de texto **T** de un bloque **Command Recognition** (reconocimiento de comandos), un bloque por valor. Introduzca este patrón en sus propiedades:

| Valor | Command Recognition | Resultado |
|-------|---------------------|--------|
| Temperatura | `\i"temperature": \i\v` | °C |
| Humedad | `\i"humidity": \i\v` | % |
| Modo de funcionamiento | `\i"operating_mode_num": \i\v` | 0 - 11, véase la tabla del paso 3 |
| Velocidad del ventilador | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Calidad del aire | `\i"air_quality_num": \i\v` | 4 = muy buena, 3 = buena, 2 = media, 1 = deficiente, 0 = mala |
| Filtro | `\i"filter_status_num": \i\v` | 0 = bien, 1 = medio, 2 = sucio (mantenimiento del filtro necesario) |

Mantenga las comillas, los dos puntos y el espacio siguiente exactamente como se muestran.

Un campo es `null` mientras no haya un número, por ejemplo `fan_speed_num` mientras el equipo funciona en su propia velocidad nocturna.

### 2.2 - Valores sí/no: bloque Status

Command Recognition lee números, no `true` ni `false`. En ese caso conecte la subscription a una entrada del bloque **Status** y use el operador `*=` (contiene):

| Condición | Valor de estado |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| en caso contrario | 0 |

La salida **Val** vale 1 mientras la alarma de humedad esté activa. Funciona con cualquier texto del mensaje, p. ej. `"fan_speed": "Night"`.

### 2.3 - ¿Está en marcha la bridge? (opcional)

| Objeto | Topic | Texto |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Evalúe el texto con un bloque Status (I1 `==` `online`).

---

## Paso 3: enviar comandos

Cree bajo el plugin un **Publish** para cada comando:

| Comando | Topic | Textos admitidos |
|--------|-------|----------------|
| Modo de funcionamiento | `ambientika/<serial>/set/operating_mode` | véase la tabla siguiente |
| Velocidad del ventilador | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Umbral de humedad | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Sensor crepuscular | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Reinicio del filtro | `ambientika/<serial>/set/reset_filter` | cualquier texto, p. ej. `1` |

El texto se envía tal cual, sin comillas. Respete mayúsculas y minúsculas.

En `Smart` y `Auto` el equipo elige la velocidad por sí mismo. Para fijar la velocidad desde Loxone, úsela junto con `ManualHeatRecovery`.

### Modos de funcionamiento

| `operating_mode_num` | Texto que se envía | Significado |
|---|---|---|
| 0 | `Smart` | Modo SMART, el equipo se regula solo con sus sensores (recomendado) |
| 1 | `Auto` | Automático |
| 2 | `ManualHeatRecovery` | Recuperación de calor a la velocidad elegida |
| 3 | `Night` | Modo noche |
| 4 | `AwayHome` | Fuera de casa |
| 5 | `Surveillance` | Vigilancia |
| 6 | `TimedExpulsion` | Extracción durante 20 minutos y vuelta al modo anterior |
| 7 | `Expulsion` | Extracción continua |
| 8 | `Intake` | Impulsión continua |
| 9 | `MasterSlaveFlow` | Flujo de aire constante del Master al Slave |
| 10 | `SlaveMasterFlow` | Flujo de aire constante del Slave al Master |
| 11 | `Off` | Apagado |

### Del número al texto: bloque Status

Los bloques de Loxone suelen trabajar con números y la bridge espera un texto. El bloque **Status** traduce: conecte su salida de texto **Txt** al Publish. Ejemplo con un bloque **Radio Buttons** para la app:

| Condición | Texto de estado |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Varios valores en un comando

El modo y la velocidad también se pueden enviar juntos, como objeto JSON al topic `ambientika/<serial>/set`. Basta un solo Publish:

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Paso 4: ejemplos

En modo SMART los equipos se regulan solos. Loxone es más útil para lo que los equipos no pueden saber.

**Extracción en el baño con solo pulsar un botón**

    [Pulsador] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

El equipo extrae aire durante 20 minutos y después vuelve por sí solo al modo anterior.

**Noche y día**

    [Noche] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Día] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Mantenimiento del filtro como notificación**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Notificación]

No conecte los valores recibidos directamente a un Publish del mismo equipo; de lo contrario, Loxone sobrescribe los cambios hechos en la app o con el mando a distancia.

---

<a id="local"></a>
## Sin nube (para usuarios avanzados)

Todo lo descrito en esta guía funciona también **completamente sin la nube de Ambientika**, con independencia de nuestros servidores: con la [Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) en modo local. Los equipos se comunican entonces directamente con su servidor doméstico.

1. Configure los equipos una vez en la app Ambientika, con zonas, Master y Slave.
2. En la carpeta de la Local App, cree el archivo `.env` a partir de `env.local.example.txt` y añada esta línea: `HA_DISCOVERY_PROFILE=addon`
3. Detenga la MQTT Bridge e inicie en su lugar la Local App en modo local: `docker compose -f docker-compose.local.yml up -d --build`
4. Redirija los equipos a su servidor doméstico, como se describe aquí: [Modo local sin servidor](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.es.md)

La bridge local utiliza entonces los mismos topics, valores y comandos que esta guía. Hay tres diferencias:

- Envíe el modo y la velocidad por separado; el comando JSON combinado no está disponible.
- El estado de NeuraCell-X&reg; está en este topic, sin el campo `override_active`: `ambientika/neuracell/addon_state`
- Los equipos no reciben datos meteorológicos del servidor.

---

## NeuraCell-X&reg;

Con un medidor de radón Ambientika o con el control del punto de rocío (Taupunktsteuerung), NeuraCell-X&reg; (patente en trámite) publica su estado en JSON. Cree una **Subscription** con el topic `ambientika/neuracell/state`:

| Valor | Bloque | Patrón o condición |
|-------|-------|----------------------|
| Protección contra el radón activa | Status | I1 `*=` `"radon_protection": true` |
| Ventilación en pausa, aire demasiado húmedo | Status | I1 `*=` `"dewpoint_block": true` |
| Alguna protección activa | Status | I1 `*=` `"override_active": true` |
| Nivel de radón en Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Punto de rocío interior en °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Punto de rocío exterior en °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Mientras la protección contra el radón está activa, NeuraCell-X&reg; regula los ventiladores de modo que se crea una zona de sobrepresión en la estancia. Los modos enviados durante ese tiempo se aplican cuando termina la protección (la extracción de 20 minutos no se recupera).

*NeuraCell-X&reg; es una marca registrada de S&uuml;dwind / Ambientika. Patente en trámite.*

---

## Conviene saber

- **Retardo:** la bridge lee los equipos cada 30 segundos (`POLL_INTERVAL`) y Loxone evalúa una subscription como máximo cada 2 segundos. Un cambio hecho en la app aparece por tanto en Loxone al cabo de poco tiempo.
- **Comandos sin retain:** el bróker volvería a entregar un comando guardado en cada inicio de la bridge. Deje *retain* desactivado para los topics bajo `/set`.
- **Los nombres en Loxone Config** pueden variar ligeramente según la versión y el idioma.

## Solución de problemas

| Problema | Solución |
|---------|----------|
| El plugin no está en línea | Compruebe la dirección IP, el puerto, el usuario y la contraseña del bróker; el Client ID debe ser único |
| La subscription permanece vacía | Compare el número de serie del topic con el registro de la bridge; compruebe que la bridge está en marcha |
| El texto llega, pero Command Recognition muestra 0 | Compare el patrón con la tabla, incluido el espacio después de los dos puntos |
| Un comando no tiene efecto | El registro de la bridge muestra `Command received` con el texto recibido. Si falta la línea, compruebe el topic; si le sigue `Invalid value`, compruebe la escritura |
| Un equipo acoplado no sigue | Envíe el comando al Master de la zona |

Para ver lo que publica la bridge, con independencia de Loxone:

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Todos los topics, valores y ajustes: [guía principal](../../README.md#mqtt-topics) (en inglés)
