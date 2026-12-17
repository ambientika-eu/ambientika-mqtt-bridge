🌐 [EN](README.md) · [DE](README.de.md) · [IT](README.it.md) · **FR** · [ES](README.es.md) · [NL](README.nl.md) · [PL](README.pl.md) · [PT](README.pt.md) · [SV](README.sv.md) · [DA](README.da.md) · [CS](README.cs.md) · [SL](README.sl.md)

<p align="center">
  <img src="neuracell-x-logo.png" alt="NeuraCell-X (patent-pending)" width="420">
</p>

> **Powered by NeuraCell-X&reg;** &mdash; l'AI Neural Control System en instance de brevet (protection active contre le radon et ventilation pilotée par le point de rosée).

# Ambientika – Flow Node-RED

Ce dossier contient un flow Node-RED à importer. Il affiche les valeurs de vos unités Ambientika et les pilote via l'[Ambientika MQTT Bridge](../../README.md).

## Prérequis

1. Les unités sont **configurées dans l'application Ambientika** et y fonctionnent.
2. L'**Ambientika MQTT Bridge** et un **broker MQTT** fonctionnent, voir « Quick Start » dans le [guide principal](../../README.md). Le fichier compose démarre les deux.
3. **Node-RED** est installé (seul, comme module complémentaire de Home Assistant ou sur un Raspberry Pi).

## Importer le flow

1. Ouvrez Node-RED dans le navigateur (en général `http://localhost:1880`).
2. Menu en haut à droite → **Import**.
3. Choisissez le fichier [`ambientika-flow.json`](ambientika-flow.json) ou collez son contenu.
4. Double-cliquez sur le nœud **Local MQTT Broker** et saisissez l'adresse de votre broker, avec ses identifiants s'il en a.
5. Cliquez sur **Deploy**.

## Ce que contient le flow

| Partie | Fonction |
|---|---|
| Valeurs des unités | Lit `ambientika/+/state` et affiche le mode, la vitesse, la température, l'humidité, la qualité de l'air et le filtre de chaque unité dans le panneau de débogage. |
| Quelle unité les boutons pilotent | Le premier Master qui se signale. Pour choisir une autre unité, saisissez son numéro de série dans le nœud **Use this unit** et appuyez sur son bouton. Pour une zone couplée, choisissez le Master. |
| Mode de fonctionnement | Boutons pour Smart (recommandé), Auto, Nuit, extraction pendant 20 minutes et Arrêt. |
| Vitesse du ventilateur | Low, Medium, High. Envoyée avec la récupération de chaleur manuelle, car en Smart et Auto l'unité choisit elle-même la vitesse. |
| Seuil d'humidité | Dry, Normal, Moist : le seuil du capteur d'humidité de l'unité. |
| Programmation horaire | Exemple : mode nuit à 22 h 00, mode Smart à 7 h 00. Modifiez les heures dans les deux nœuds inject. |
| Entretien des filtres | Une notification lorsque l'entretien des filtres d'une unité devient nécessaire. |
| Hors ligne | Une notification lorsqu'une unité ou la bridge passe hors ligne, et lorsqu'elle revient. |
| NeuraCell-X&reg; | État de la protection radon et de la régulation par point de rosée, avec une alerte dès que l'une des deux démarre. |

## Topics MQTT utilisés par le flow

| Topic | Sens | Contenu |
|---|---|---|
| `ambientika/<serial>/state` | entrée | toutes les valeurs d'une unité (JSON) |
| `ambientika/<serial>/availability`, `ambientika/bridge/availability` | entrée | `online` / `offline` |
| `ambientika/neuracell/state` | entrée | NeuraCell-X&reg; (JSON) |
| `ambientika/<serial>/set/operating_mode` | sortie | `Smart`, `Auto`, `ManualHeatRecovery`, `Night`, `AwayHome`, `Surveillance`, `TimedExpulsion`, `Expulsion`, `Intake`, `MasterSlaveFlow`, `SlaveMasterFlow`, `Off` |
| `ambientika/<serial>/set/fan_speed` | sortie | `Low`, `Medium`, `High` |
| `ambientika/<serial>/set/humidity_level` | sortie | `Dry`, `Normal`, `Moist` |

Tous les topics, valeurs et réglages : [guide principal](../../README.md#mqtt-topics) (en anglais)

## Notifications sur votre téléphone

Les notifications se terminent dans un nœud de débogage. Reliez leur sortie à un nœud pour Telegram, Pushover ou l'e-mail (par exemple `node-red-contrib-telegrambot`) pour les recevoir sur votre téléphone.

## Avec ou sans cloud

L'Ambientika MQTT Bridge lit et pilote les unités via le cloud Ambientika et a donc besoin d'Internet.

Pour les utilisateurs avancés qui souhaitent être indépendants de nos serveurs : le flow fonctionne sans modification avec l'[Ambientika Local App](https://github.com/ambientika-eu/ambientika-local-app) en mode local (`HA_DISCOVERY_PROFILE=addon`). Les unités communiquent alors directement avec votre serveur domestique, entièrement sans cloud.

## Licence

MIT – [LICENSE](../../LICENSE)

*NeuraCell-X&reg; est une marque déposée de S&uuml;dwind / Ambientika. Brevet en instance.*
