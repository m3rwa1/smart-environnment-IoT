import json
import os
import random
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
from dotenv import load_dotenv

# Charge les variables depuis le fichier .env (utile en test local)
load_dotenv()

# === Configuration MQTT depuis les variables d'environnement ===
MQTT_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "iot_user")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")
PUBLISH_INTERVAL = int(os.getenv("PUBLISH_INTERVAL", "5"))

# === Définition des 3 salles virtuelles et de leurs caractéristiques ===
ROOMS = {
    "101": {
        "device_id": "sensor_room_101",
        "room_name": "Salle 101 - Salle de cours",
        "room_type": "classroom",
        "temperature": 21.8,
        "humidity": 45.0,
        "co2": 580,
        "occupied": True,
        "ventilation": "OFF",
        "hvac": "OFF",
    },
    "102": {
        "device_id": "sensor_room_102",
        "room_name": "Salle 102 - Laboratoire informatique",
        "room_type": "computer_lab",
        "temperature": 23.2,
        "humidity": 42.0,
        "co2": 650,
        "occupied": True,
        "ventilation": "OFF",
        "hvac": "OFF",
    },
    "103": {
        "device_id": "sensor_room_103",
        "room_name": "Salle 103 - Bureau administratif",
        "room_type": "office",
        "temperature": 21.0,
        "humidity": 48.0,
        "co2": 480,
        "occupied": False,
        "ventilation": "OFF",
        "hvac": "OFF",
    },
}


def on_connect(client, userdata, flags, reason_code, properties):
    """Callback exécuté lors de la connexion au broker Mosquitto."""
    if reason_code == 0:
        print(f"[SENSORS] Connecté au broker MQTT ({MQTT_HOST}:{MQTT_PORT})", flush=True)
        # Écoute les états réels des actionneurs pour ajuster la physique simulée
        client.subscribe("smartenv/rooms/+/actuators/+/state", qos=1)
        # Écoute les commandes de simulation (pour provoquer des pics lors des tests)
        client.subscribe("smartenv/sim/override", qos=1)
    else:
        print(f"[SENSORS] Échec connexion MQTT, code={reason_code}", flush=True)


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    """Callback exécuté en cas de déconnexion du broker."""
    print(f"[SENSORS] Déconnecté du broker MQTT (code={reason_code}). Reconnexion auto...", flush=True)


def on_message(client, userdata, msg):
    """Réception des états d'actionneurs ou d'ordres de dégradation simulée."""
    topic = msg.topic
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as err:
        print(f"[SENSORS] Message JSON ignoré sur {topic} : {err}", flush=True)
        return

    # 1. Mise à jour de l'état connu des actionneurs
    if "/actuators/" in topic and topic.endswith("/state"):
        parts = topic.split("/")
        if len(parts) >= 6:
            room_id = parts[2]
            actuator_type = parts[4]
            state_val = payload.get("state", "OFF")
            if room_id in ROOMS and actuator_type in ("ventilation", "hvac"):
                ROOMS[room_id][actuator_type] = state_val
                print(
                    f"[SENSORS] Actionneur mis à jour Salle {room_id} : {actuator_type} -> {state_val}",
                    flush=True,
                )

    # 2. Override manuel pour les scénarios de démonstration (ex: pic de CO2)
    elif topic == "smartenv/sim/override":
        room_id = str(payload.get("room_id", ""))
        if room_id in ROOMS:
            for key in ("temperature", "humidity", "co2", "occupied"):
                if key in payload:
                    ROOMS[room_id][key] = payload[key]
            print(f"[SENSORS] Simulation forcée sur Salle {room_id} : {payload}", flush=True)


def update_room_physics(room_id, room):
    """Fait évoluer de façon réaliste la température, l'humidité et le CO2."""
    # Variation aléatoire occasionnelle de l'occupation
    if random.random() < 0.03:
        room["occupied"] = not room["occupied"]

    # --- Évolution du CO2 (ppm) ---
    if room["ventilation"] == "ON":
        # La ventilation renouvelle l'air rapidement vers ~420 ppm
        co2_delta = random.randint(-95, -45)
    elif room["occupied"]:
        # Une salle occupée sans ventilation accumule du CO2 (surtout 101 et 102)
        gain = 25 if room_id in ("101", "102") else 12
        co2_delta = random.randint(5, gain)
    else:
        # Salle vide : légère dissipation naturelle
        co2_delta = random.randint(-12, 3)

    room["co2"] = max(400, min(2500, int(room["co2"] + co2_delta)))

    # --- Évolution de la température (°C) ---
    if room["hvac"] == "COOL":
        temp_delta = random.uniform(-0.45, -0.20)
    elif room["hvac"] == "HEAT":
        temp_delta = random.uniform(0.20, 0.45)
    else:
        # Le labo info (102) chauffe un peu plus à cause des PC
        base_drift = 0.08 if (room_id == "102" and room["occupied"]) else 0.02
        temp_delta = random.uniform(-0.10, 0.12) + base_drift

    room["temperature"] = round(max(15.0, min(35.0, room["temperature"] + temp_delta)), 2)

    # --- Évolution de l'humidité (%) ---
    hum_delta = random.uniform(-0.4, 0.4)
    if room["ventilation"] == "ON":
        hum_delta -= 0.2
    room["humidity"] = round(max(20.0, min(85.0, room["humidity"] + hum_delta)), 2)


def connect_with_retry(client):
    """Tente de se connecter en boucle sans planter si Mosquitto démarre plus tard."""
    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            return
        except Exception as exc:
            print(
                f"[SENSORS] Broker indisponible ({MQTT_HOST}:{MQTT_PORT}) : {exc}. Nouvel essai dans 5s...",
                flush=True,
            )
            time.sleep(5)


def main():
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="smartenv_sensors_simulator",
    )
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    connect_with_retry(client)
    client.loop_start()

    print(f"[SENSORS] Démarrage de la simulation (envoi toutes les {PUBLISH_INTERVAL}s)...", flush=True)
    try:
        while True:
            now_iso = datetime.now(timezone.utc).isoformat()
            for room_id, room in ROOMS.items():
                update_room_physics(room_id, room)

                payload = {
                    "device_id": room["device_id"],
                    "room_id": room_id,
                    "room_name": room["room_name"],
                    "room_type": room["room_type"],
                    "timestamp": now_iso,
                    "temperature": room["temperature"],
                    "humidity": room["humidity"],
                    "co2": room["co2"],
                    "occupied": room["occupied"],
                }

                topic = f"smartenv/rooms/{room_id}/telemetry"
                result = client.publish(topic, json.dumps(payload), qos=1)
                if result.rc == mqtt.MQTT_ERR_SUCCESS:
                    print(
                        f"[SENSORS] Publié {topic} -> T={payload['temperature']}°C, "
                        f"H={payload['humidity']}%, CO2={payload['co2']}ppm, Occ={payload['occupied']}",
                        flush=True,
                    )
                else:
                    print(f"[SENSORS] Erreur publication sur {topic} (rc={result.rc})", flush=True)

            time.sleep(PUBLISH_INTERVAL)
    except KeyboardInterrupt:
        print("[SENSORS] Arrêt demandé par l'utilisateur.", flush=True)
    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()