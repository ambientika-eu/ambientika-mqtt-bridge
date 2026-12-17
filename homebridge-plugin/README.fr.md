🌐 [EN](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.md) · [DE](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.de.md) · [IT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.it.md) · **FR** · [ES](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.es.md) · [NL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.nl.md) · [PL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pl.md) · [PT](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.pt.md) · [SV](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sv.md) · [DA](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.da.md) · [CS](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.cs.md) · [SL](https://github.com/ambientika-eu/ambientika-mqtt-bridge/blob/main/homebridge-plugin/README.sl.md)

<p align="center">
  <img src="https://raw.githubusercontent.com/ambientika-eu/ambientika-mqtt-bridge/main/homebridge-plugin/neuracell-x-logo.png" alt="NeuraCell-X® (patent-pending)" width="440">
</p>

> **Powered by NeuraCell-X®** — l'AI Neural Control System en instance de brevet (protection active contre le radon et ventilation pilotée par le point de rosée).

# homebridge-ambientika

**Apple Home pour les appareils de ventilation Ambientika**

Ce plugin [Homebridge](https://homebridge.io) intègre Ambientika SMART et OFFICE à l'app Maison d'Apple. Il fonctionne avec l'[Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) : la bridge lit et pilote les unités, le plugin les affiche dans HomeKit.

## Ce qui apparaît dans l'app Maison

Chaque unité de votre compte Ambientika apparaît d'elle-même, sous forme de purificateur d'air portant le nom de sa pièce :

| Dans l'app Maison | Fonction |
|---|---|
| Marche / Arrêt | Arrêt correspond au mode Off. Marche revient au dernier mode, à Smart s'il n'y en a pas. |
| Automatique / Manuel | Automatique correspond au mode SMART : l'unité se régule seule grâce à ses capteurs. Manuel correspond à la récupération de chaleur à la vitesse choisie. |
| Vitesse du ventilateur | Basse, moyenne, haute (33 / 66 / 100 %). Choisir une vitesse fait passer en récupération de chaleur manuelle, car en mode SMART l'unité choisit elle-même la vitesse. |
| Humidité, température, qualité de l'air | Les valeurs des capteurs de l'unité. |
| Filtre | Indique quand l'entretien des filtres est nécessaire. |
| NeuraCell-X® | Un accessoire à part avec deux capteurs : protection radon active, ventilation mise en pause par la régulation par point de rosée. |

**Unités couplées :** un Slave fonctionne avec le Master de sa zone. Ce que vous réglez sur la vignette d'un Slave est envoyé à son Master.

**Pas de réponse :** affiché tant qu'une unité ou la bridge est hors ligne, à la place de valeurs qui ne sont plus exactes.

## Prérequis

1. Les unités sont **configurées dans l'application Ambientika** et y fonctionnent.
2. [Homebridge](https://homebridge.io) 1.6 ou plus récent, 2.x également.
3. L'[Ambientika MQTT Bridge](https://github.com/ambientika-eu/ambientika-mqtt-bridge#readme) et un broker MQTT fonctionnent.

## Installation

1. Ouvrez l'interface de Homebridge et allez dans **Plugins**.
2. Recherchez **homebridge-ambientika** et installez-le.
3. Dans les réglages du plugin, saisissez l'adresse de votre broker MQTT, avec le nom d'utilisateur et le mot de passe si le broker les demande.
4. Redémarrez Homebridge. Les unités apparaissent dans l'app Maison.

Sans l'interface : installez le plugin avec npm et ajoutez la plateforme à `config.json` :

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

| Option | Par défaut | Signification |
|---|---|---|
| `mqttHost` | `localhost` | Nom d'hôte ou adresse IP du broker MQTT |
| `mqttPort` | `1883` | Port du broker MQTT |
| `mqttUsername`, `mqttPassword` | | Identifiants du broker MQTT ; vide s'il autorise l'accès sans identifiants |
| `topicPrefix` | `ambientika` | Préfixe des topics de la bridge ; à modifier seulement s'il a été changé dans la bridge |
| `discoveryPrefix` | `homeassistant` | C'est ici que le plugin lit le nom de pièce des nouvelles unités (préfixe discovery de la bridge) |

## Siri

Siri comprend les commandes habituelles, par exemple :

- « Dis Siri, éteins la ventilation. »
- « Dis Siri, quelle est l'humidité dans la chambre ? »

## Google Home et Amazon Alexa

Pour Google Home et Amazon Alexa, utilisez [matterbridge-ambientika](https://github.com/ambientika-eu/matterbridge-ambientika) (Matter) : le ventilateur avec ses vitesses et les capteurs y sont disponibles. Les extensions Homebridge pour Google et Alexa ne transmettent qu'une partie d'un purificateur d'air : `homebridge-alexa` marche/arrêt et la température, `homebridge-gsh` la température et l'humidité.

## Avec ou sans cloud

L'Ambientika MQTT Bridge lit et pilote les unités via le cloud Ambientika et a donc besoin d'Internet.

Pour les utilisateurs avancés qui souhaitent être indépendants de nos serveurs : le plugin fonctionne sans modification avec l'[Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) en mode local (`HA_DISCOVERY_PROFILE=addon`). Les unités communiquent alors directement avec votre serveur domestique, entièrement sans cloud. En mode local, utilisez la vignette du Master pour une zone couplée.

## Dépannage

| Problème | Solution |
|---|---|
| Aucune unité n'apparaît | Vérifiez l'adresse et les identifiants du broker MQTT dans les réglages du plugin, et que la bridge fonctionne. Le journal de Homebridge affiche `Connected to MQTT broker`. |
| Une unité affiche « Pas de réponse » | L'unité ou la bridge est hors ligne. Vérifiez l'unité dans l'application Ambientika et le journal de la bridge. |
| Une unité s'appelle `Ambientika <serial>` | Le nom de la pièce n'était pas disponible lors de l'ajout de l'unité. Renommez-la dans l'app Maison. |

## Licence

MIT

*NeuraCell-X&reg; est une marque déposée de S&uuml;dwind / Ambientika. Brevet en instance.*
