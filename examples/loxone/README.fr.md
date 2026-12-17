🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · **FR** · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; l'AI Neural Control System en instance de brevet (protection active contre le radon et ventilation pilotée par le point de rosée).

# Ambientika – Guide pour Loxone

Ce guide explique comment relier Ambientika SMART et OFFICE à un **Miniserver Loxone** avec l'[Ambientika MQTT Bridge](../../README.md) et le plugin MQTT de Loxone Config.

## La voie rapide : des modèles prêts à l’emploi

L’[Ambientika Gateway](../../gateway/README.md) génère les modèles pour Loxone Config pour vos unités : des entrées virtuelles HTTP pour toutes les valeurs et des sorties virtuelles pour toutes les commandes, avec l’adresse déjà renseignée. Vous importez deux fichiers par unité. Cela fonctionne avec chaque Miniserver, même sans le plugin MQTT et sans sa limite de 16 subscriptions.

Démarrez-le avec `docker compose --profile gateway up -d --build`, ouvrez `http://<server>:8099` et téléchargez-y les modèles. La suite de ce guide décrit la méthode manuelle avec le plugin MQTT.

## Architecture

```
Unités Ambientika (Wi-Fi)
        |
        v
Ambientika cloud
        |
        v
Ambientika MQTT Bridge  (Raspberry Pi / NAS / serveur domestique, toujours allumé)
        |
        v
MQTT broker             (p. ex. Mosquitto, peut fonctionner sur la même machine)
        |
        v
Loxone Miniserver       (MQTT plugin)
```

La bridge lit et pilote les unités via le cloud Ambientika et a donc besoin d'Internet. Aucun câble vers les unités n'est nécessaire. Cela fonctionne aussi entièrement sans cloud, voir [Sans cloud](#local).

## Prérequis

1. Les unités sont **configurées dans l'application Ambientika** et y fonctionnent.
2. L'**Ambientika MQTT Bridge** et un **broker MQTT** fonctionnent, voir « Quick Start » dans le [guide principal](../../README.md). Le fichier compose démarre les deux.
3. Un **Miniserver Loxone compatible avec le plugin MQTT**. Le Miniserver Gen. 1 ne l'est pas, voir la [documentation Loxone](https://www.loxone.com/frfr/kb/mqtt/).
4. Une version de **Loxone Config** qui contient le plugin MQTT.

Le plugin se connecte à un seul broker et permet **16 subscriptions et 16 publishes** par Miniserver. Une subscription par unité suffit, car toutes les valeurs arrivent dans un seul message.

### Numéro de série

Dans tous les topics, remplacez `<serial>` par le numéro de série de votre unité. Au démarrage, la bridge inscrit les numéros de série dans son journal (`docker compose logs ambientika-bridge`). `ambientika` est le préfixe par défaut (`MQTT_TOPIC_PREFIX`).

### Unités couplées

Les unités d'une zone fonctionnent avec leur **Master**. Pour chaque zone, abonnez-vous au Master et n'envoyez les commandes qu'au Master ; les Slaves suivent.

---

## Étape 1 : ajouter le plugin MQTT

1. Ouvrez **Loxone Config** et connectez-vous à votre Miniserver.
2. Ajoutez le plugin **MQTT** dans les périphériques réseau (**Network Periphery**).
3. Saisissez les réglages :

| Réglage | Valeur |
|---------|-------|
| Broker address | adresse IP de votre broker MQTT, p. ex. `192.168.1.100` |
| Broker port | `1883` |
| Client ID | un nom qu'aucun autre client MQTT n'utilise, p. ex. `loxone-miniserver` |
| Username / Password | comme défini dans votre broker ; vide s'il autorise l'accès anonyme |

4. Enregistrez dans le Miniserver et vérifiez l'**Onlinestatus** du plugin.

---

## Étape 2 : recevoir les valeurs

Créez sous le plugin une **Subscription** pour chaque unité (pour une zone : le Master) :

| Objet | Topic |
|--------|-------|
| Subscription | `ambientika/<serial>/state` |

Elle fournit un texte comme celui-ci (abrégé) :

```json
{"operating_mode": "Smart", "fan_speed": "Medium", "temperature": 21, "humidity": 52, "air_quality": "Good", "humidity_alarm": false, "operating_mode_num": 0, "fan_speed_num": 2, "air_quality_num": 3, "filter_status_num": 0}
```

### 2.1 - Nombres : bloc Command Recognition

Reliez la subscription à l'entrée texte **T** d'un bloc **Command Recognition** (reconnaissance de commande), un bloc par valeur. Saisissez ce modèle dans ses propriétés :

| Valeur | Command Recognition | Résultat |
|-------|---------------------|--------|
| Température | `\i"temperature": \i\v` | °C |
| Humidité | `\i"humidity": \i\v` | % |
| Mode de fonctionnement | `\i"operating_mode_num": \i\v` | 0 - 11, voir le tableau de l'étape 3 |
| Vitesse du ventilateur | `\i"fan_speed_num": \i\v` | 1 = Low, 2 = Medium, 3 = High |
| Qualité de l'air | `\i"air_quality_num": \i\v` | 4 = très bonne, 3 = bonne, 2 = moyenne, 1 = médiocre, 0 = mauvaise |
| Filtre | `\i"filter_status_num": \i\v` | 0 = bon, 1 = moyen, 2 = encrassé (entretien du filtre nécessaire) |

Conservez exactement les guillemets, les deux-points et l'espace qui suit.

Un champ vaut `null` tant qu'il n'existe pas de nombre, par exemple `fan_speed_num` lorsque l'unité fonctionne à sa propre vitesse de nuit.

### 2.2 - Valeurs oui/non : bloc Status

Command Recognition lit des nombres, pas `true` ni `false`. Dans ce cas, reliez la subscription à une entrée du bloc **Status** et utilisez l'opérateur `*=` (contient) :

| Condition | Valeur d'état |
|-----------|--------------|
| I1 `*=` `"humidity_alarm": true` | 1 |
| sinon | 0 |

La sortie **Val** vaut alors 1 tant que l'alarme d'humidité est active. Cela fonctionne avec tous les textes du message, p. ex. `"fan_speed": "Night"`.

### 2.3 - La bridge fonctionne-t-elle ? (facultatif)

| Objet | Topic | Texte |
|--------|-------|------|
| Subscription | `ambientika/bridge/availability` | `online` / `offline` |
| Subscription | `ambientika/<serial>/availability` | `online` / `offline` |

Évaluez le texte avec un bloc Status (I1 `==` `online`).

---

## Étape 3 : envoyer des commandes

Créez sous le plugin un **Publish** pour chaque commande :

| Commande | Topic | Textes acceptés |
|--------|-------|----------------|
| Mode de fonctionnement | `ambientika/<serial>/set/operating_mode` | voir le tableau ci-dessous |
| Vitesse du ventilateur | `ambientika/<serial>/set/fan_speed` | `Low`, `Medium`, `High` |
| Seuil d'humidité | `ambientika/<serial>/set/humidity_level` | `Dry`, `Normal`, `Moist` |
| Capteur crépusculaire | `ambientika/<serial>/set/light_sensor_level` | `Off`, `Low`, `Medium` |
| Réinitialisation du filtre | `ambientika/<serial>/set/reset_filter` | n'importe quel texte, p. ex. `1` |

Le texte est envoyé tel quel, sans guillemets. Respectez les majuscules et les minuscules.

En `Smart` et `Auto`, l'unité choisit elle-même la vitesse. Pour imposer une vitesse depuis Loxone, utilisez-la avec `ManualHeatRecovery`.

### Modes de fonctionnement

| `operating_mode_num` | Texte à envoyer | Signification |
|---|---|---|
| 0 | `Smart` | Mode SMART, l'unité se régule seule grâce à ses capteurs (recommandé) |
| 1 | `Auto` | Automatique |
| 2 | `ManualHeatRecovery` | Récupération de chaleur à la vitesse choisie |
| 3 | `Night` | Mode nuit |
| 4 | `AwayHome` | Absence |
| 5 | `Surveillance` | Surveillance |
| 6 | `TimedExpulsion` | Extraction pendant 20 minutes, puis retour au mode précédent |
| 7 | `Expulsion` | Extraction continue |
| 8 | `Intake` | Insufflation continue |
| 9 | `MasterSlaveFlow` | Flux d'air constant du Master vers le Slave |
| 10 | `SlaveMasterFlow` | Flux d'air constant du Slave vers le Master |
| 11 | `Off` | Arrêt |

### Du nombre au texte : bloc Status

Les blocs Loxone travaillent le plus souvent avec des nombres, la bridge attend un texte. Le bloc **Status** traduit : reliez sa sortie texte **Txt** au Publish. Exemple avec un bloc **Radio Buttons** pour l'application :

| Condition | Texte d'état |
|-----------|-------------|
| I1 `==` 1 | `Smart` |
| I1 `==` 2 | `Night` |
| I1 `==` 3 | `TimedExpulsion` |
| I1 `==` 4 | `Off` |

### Plusieurs valeurs dans une commande

Le mode et la vitesse peuvent aussi être envoyés ensemble, sous forme d'objet JSON au topic `ambientika/<serial>/set`. Un seul Publish suffit :

```
{"operating_mode": "ManualHeatRecovery", "fan_speed": "High"}
```

---

## Étape 4 : exemples

En mode SMART, les unités se régulent seules. Loxone est surtout utile pour ce que les unités ne peuvent pas savoir.

**Extraction dans la salle de bains par simple pression**

    [Bouton-poussoir] -> [Status: "TimedExpulsion"] -> [Publish .../set/operating_mode]

L'unité extrait l'air pendant 20 minutes, puis revient d'elle-même au mode précédent.

**Nuit et jour**

    [Nuit] -> [Status: "Night"] -> [Publish .../set/operating_mode]
    [Jour] -> [Status: "Smart"] -> [Publish .../set/operating_mode]

**Entretien du filtre sous forme de notification**

    [Subscription .../state] -> [Command Recognition filter_status_num] -> [= 2] -> [Notification]

Ne reliez pas directement les valeurs reçues à un Publish de la même unité, sinon Loxone écrase les modifications faites dans l'application ou avec la télécommande.

---

<a id="local"></a>
## Sans cloud (pour utilisateurs avancés)

Tout ce que décrit ce guide fonctionne aussi **entièrement sans le cloud Ambientika**, indépendamment de nos serveurs : avec l'[Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) en mode local. Les unités communiquent alors directement avec votre serveur domestique.

1. Configurez une fois les unités dans l'application Ambientika, avec les zones, le Master et les Slaves.
2. Dans le dossier de la Local App, créez le fichier `.env` à partir de `env.local.example.txt` et ajoutez cette ligne : `HA_DISCOVERY_PROFILE=addon`
3. Arrêtez la MQTT Bridge et démarrez à sa place la Local App en mode local : `docker compose -f docker-compose.local.yml up -d --build`
4. Redirigez les unités vers votre serveur domestique, comme décrit ici : [Mode local sans serveur](https://github.com/ambientika-eu/ambientika-local-app/blob/main/docs/README_LOCAL_CLOUDLESS.fr.md)

La bridge locale utilise alors les mêmes topics, valeurs et commandes que ce guide. Il y a trois différences :

- Envoyez le mode et la vitesse séparément ; la commande JSON combinée n'est pas disponible.
- L'état de NeuraCell-X&reg; se trouve sur ce topic, sans le champ `override_active` : `ambientika/neuracell/addon_state`
- Les unités ne reçoivent pas de données météo du serveur.

---

## NeuraCell-X&reg;

Avec un appareil de mesure du radon Ambientika ou la régulation par point de rosée (Taupunktsteuerung), NeuraCell-X&reg; (en instance de brevet) publie son état en JSON. Créez une **Subscription** avec le topic `ambientika/neuracell/state` :

| Valeur | Bloc | Modèle ou condition |
|-------|-------|----------------------|
| Protection radon active | Status | I1 `*=` `"radon_protection": true` |
| Ventilation en pause, air trop humide | Status | I1 `*=` `"dewpoint_block": true` |
| Une protection quelconque active | Status | I1 `*=` `"override_active": true` |
| Taux de radon en Bq/m³ | Command Recognition | `\i"radon": \i\v` |
| Point de rosée intérieur en °C | Command Recognition | `\i"indoor_dew_point": \i\v` |
| Point de rosée extérieur en °C | Command Recognition | `\i"outdoor_dew_point": \i\v` |

Tant que la protection radon est active, NeuraCell-X&reg; pilote les ventilateurs de façon à créer une zone de surpression dans la pièce. Les modes envoyés pendant ce temps sont appliqués dès la fin de la protection (l'extraction de 20 minutes n'est pas rattrapée).

*NeuraCell-X&reg; est une marque déposée de S&uuml;dwind / Ambientika. Brevet en instance.*

---

## Bon à savoir

- **Délai :** la bridge lit les unités toutes les 30 secondes (`POLL_INTERVAL`) et Loxone évalue une subscription au maximum toutes les 2 secondes. Une modification faite dans l'application apparaît donc dans Loxone après un court instant.
- **Commandes sans retain :** le broker transmettrait à nouveau une commande mémorisée à chaque démarrage de la bridge. Laissez *retain* désactivé pour les topics sous `/set`.
- **Les noms dans Loxone Config** peuvent varier légèrement selon la version et la langue.

## Dépannage

| Problème | Solution |
|---------|----------|
| Le plugin n'est pas en ligne | Vérifiez l'adresse IP, le port, le nom d'utilisateur et le mot de passe du broker ; le Client ID doit être unique |
| La subscription reste vide | Comparez le numéro de série du topic avec le journal de la bridge ; vérifiez que la bridge fonctionne |
| Le texte arrive, mais Command Recognition affiche 0 | Comparez le modèle avec le tableau, y compris l'espace après les deux-points |
| Une commande reste sans effet | Le journal de la bridge affiche `Command received` avec le texte reçu. Si la ligne manque, vérifiez le topic ; si elle est suivie de `Invalid value`, vérifiez l'orthographe |
| Une unité couplée ne suit pas | Envoyez la commande au Master de la zone |

Pour voir ce que publie la bridge, indépendamment de Loxone :

```bash
mosquitto_sub -h 192.168.1.100 -v -t 'ambientika/#'
```

---

Tous les topics, valeurs et réglages : [guide principal](../../README.md#mqtt-topics) (en anglais)
