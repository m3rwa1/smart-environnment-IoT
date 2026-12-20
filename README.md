# Smart Environment — Surveillance et régulation environnementale 

Plateforme IoT complète et conteneurisée simulant la surveillance et la régulation automatique (CO₂, température, humidité) de trois salles virtuelles (**Salle 101**, **Salle 102**, **Salle 103**).

## 1. Architecture en couches
- **Objets IoT (Python 3.11)** : Simulateurs de capteurs (`sensors/`) et d'actionneurs (`actuators/` : ventilation et climatisation/chauffage avec retour d'état réel).
- **Communication (MQTT)** : Broker **Eclipse Mosquitto 2** sécurisé par authentification (`allow_anonymous false`).
- **Passerelle Edge & Plateforme (Node-RED)** : Validation JSON, filtrage des valeurs aberrantes, calcul des états (`normal`, `attention`, `critique`), hystérésis et modes `AUTO` / `MANUAL`.
- **Stockage persistant (PostgreSQL 16)** : Tables `rooms`, `measurements`, `alerts`, `commands`, `actuator_states` sur volume Docker persistant.
- **Application (Node-RED Dashboard 2.0)** : Supervision temps réel, historique, alertes et commandes manuelles.
- **Déploiement** : Docker & Docker Compose.

## 2. Prérequis
- Windows 10/11 (ou Linux/macOS)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) avec Docker Compose v2

## 3. Installation et configuration
1. Copier `.env.example` vers `.env` et renseigner les secrets (`MQTT_USER`, `MQTT_PASSWORD`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `NODERED_USER`, `NODERED_PASSWORD`).
2. Générer le fichier de mots de passe Mosquitto :
```powershell
docker run --rm -v "${PWD}/mosquitto/config:/mosquitto/config" eclipse-mosquitto:2 sh -c "mosquitto_passwd -b -c /mosquitto/config/passwd iot_user SmartEnvMqtt2026 && chown 1883:1883 /mosquitto/config/passwd && chmod 644 /mosquitto/config/passwd"
```
3. Construire les images Docker personnalisées :
```powershell
docker build -t smartenv-nodered:latest ./nodered
docker build -t smartenv-sensors:latest ./sensors
docker build -t smartenv-actuators:latest ./actuators
```

## 4. Lancement de la plateforme
```powershell
docker compose up -d
docker compose ps
```
- **Éditeur Node-RED** : `http://localhost:1880` (identifiants `.env`)
  *(Au premier lancement, saisir `${MQTT_USER}` / `${MQTT_PASSWORD}` dans le nœud Mosquitto et `${POSTGRES_USER}` / `${POSTGRES_PASSWORD}` dans le nœud PostgreSQL puis cliquer sur **Déployer**.)*
- **Dashboard 2.0** : `http://localhost:1880/dashboard`

Pour arrêter la plateforme (en conservant les données) :
```powershell
docker compose down
```

## 5. Convention des topics MQTT
- Télémétrie capteurs : `smartenv/rooms/<room_id>/telemetry` (QoS 1)
- Commandes actionneurs : `smartenv/rooms/<room_id>/actuators/<ventilation|hvac>/command` (QoS 1)
- État réel actionneurs : `smartenv/rooms/<room_id>/actuators/<ventilation|hvac>/state` (QoS 1, `retain=True`)
- Override simulation (test) : `smartenv/sim/override` (QoS 1)

## 6. Scénarios de test et démonstration

### A. Provoquer un pic de CO₂ en Salle 102 (régulation automatique)
```powershell
docker exec iot-mosquitto mosquitto_pub -h localhost -p 1883 -u iot_user -P SmartEnvMqtt2026 -t "smartenv/sim/override" -m '{\"room_id\":\"102\",\"co2\":1450,\"temperature\":23.0,\"occupied\":true}'
```
Observer sur le Dashboard : état `CRITIQUE`, alerte générée, ventilation `ON` automatique, baisse progressive du CO₂ avec maintien par hystérésis, puis retour à `NORMAL` et `OFF` à `<= 750 ppm`.

### B. Tester la sécurité MQTT (accès anonyme refusé)
```powershell
docker exec iot-mosquitto mosquitto_pub -h localhost -p 1883 -t "smartenv/rooms/101/telemetry" -m "test"
```
Résultat attendu : `Connection Refused: not authorised`.

### C. Tester la gestion d'erreurs (JSON invalide)
```powershell
docker exec iot-mosquitto mosquitto_pub -h localhost -p 1883 -u iot_user -P SmartEnvMqtt2026 -t "smartenv/rooms/102/telemetry" -m "{json_invalide"
```
Résultat attendu : rejet propre dans les logs Node-RED (`EDGE REJET`) sans arrêt du système.

### D. Vérifier le stockage PostgreSQL
```powershell
docker exec -it iot-postgres psql -U iot_admin -d smart_environment -c "SELECT room_id, temperature, humidity, co2, room_state FROM measurements ORDER BY id DESC LIMIT 10;"
```

Réalisé par : Marwa Nia et Maryam Bekkaoui 
IA DI S5 
