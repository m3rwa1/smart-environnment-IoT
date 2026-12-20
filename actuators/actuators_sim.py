import json
import os
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv()

# === Configuration MQTT ===
MQTT_HOST = os.getenv("MQTT_BROKER_HOST", "localhost")
MQTT_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER", "iot_user")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")

# === Commandes autorisées par type d'actionneur ===
VALID_COMMANDS = {
    "ventilation": {"ON", "OFF"},
    "hvac": {"COOL", "HEAT", "OFF"},
}

# === État réel initial des actionneurs pour les 3 salles ===
ACTUATOR_STATES = {
    "101": {"ventilation": "OFF", "hvac": "OFF"},
    "102": {"ventilation": "OFF", "hvac": "OFF"},
    "103": {"ventilation": "OFF", "hvac": "OFF"},
}


def publish_state(client, room_id, actuator_type, state, source="SYSTEM"):
    """Publie l'état réel de l'actionneur avec retain=True."""
    topic = f"smartenv/rooms/{room_id}/actuators/{actuator_type}/state"
    payload = {
        "device_id": f"actuator_{actuator_type}_{room_id}",
        "room_id": room_id,
        "actuator_type": actuator_type,
        "state": state,
        "source": source,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    client.publish(topic, json.dumps(payload), qos=1, retain=True)
    print(f"[ACTUATORS] État réel publié -> {topic} : {state} (source={source})", flush=True)


def on_connect(client, userdata, flags, reason_code, properties):
    """Connexion au broker : abonnement aux commandes et publication des états initiaux."""
    if reason_code == 0:
        print(f"[ACTUATORS] Connecté au broker MQTT ({MQTT_HOST}:{MQTT_PORT})", flush=True)
        # S'abonne à toutes les commandes pour toutes les salles et tous les actionneurs
        client.subscribe("smartenv/rooms/+/actuators/+/command", qos=1)

        # Publie l'état réel actuel de chaque actionneur au démarrage
        for room_id, actuators in ACTUATOR_STATES.items():
            for actuator_type, current_state in actuators.items():
                publish_state(client, room_id, actuator_type, current_state, source="STARTUP")
    else:
        print(f"[ACTUATORS] Échec connexion MQTT, code={reason_code}", flush=True)


def on_disconnect(client, userdata, disconnect_flags, reason_code, properties):
    print(f"[ACTUATORS] Déconnecté du broker (code={reason_code}). Reconnexion auto...", flush=True)


def on_message(client, userdata, msg):
    """Réception, validation et exécution d'une commande MQTT."""
    topic = msg.topic
    parts = topic.split("/")

    # Vérification du format du topic : smartenv/rooms/<room_id>/actuators/<type>/command
    if len(parts) != 6 or parts[0] != "smartenv" or parts[1] != "rooms" or parts[3] != "actuators" or parts[5] != "command":
        print(f"[ACTUATORS] Topic invalide ignoré : {topic}", flush=True)
        return

    room_id = parts[2]
    actuator_type = parts[4]

    if room_id not in ACTUATOR_STATES or actuator_type not in VALID_COMMANDS:
        print(f"[ACTUATORS] Salle ou actionneur inconnu : salle={room_id}, type={actuator_type}", flush=True)
        return

    # Validation du JSON reçu (gestion d'erreur sans arrêt du système)
    try:
        payload = json.loads(msg.payload.decode("utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("Le payload doit être un objet JSON.")
    except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as err:
        print(f"[ACTUATORS] ERREUR : commande JSON invalide sur {topic} -> {err}", flush=True)
        return

    requested_cmd = str(payload.get("command", "")).upper().strip()
    source = str(payload.get("source", "UNKNOWN")).upper()

    # Vérification que la commande est autorisée pour cet actionneur
    if requested_cmd not in VALID_COMMANDS[actuator_type]:
        print(
            f"[ACTUATORS] ERREUR : commande '{requested_cmd}' refusée pour {actuator_type} "
            f"(autorisées : {VALID_COMMANDS[actuator_type]})",
            flush=True,
        )
        # On republie l'état réel inchangé pour garantir la cohérence avec la plateforme
        current_state = ACTUATOR_STATES[room_id][actuator_type]
        publish_state(client, room_id, actuator_type, current_state, source="REJECTED")
        return

    # Exécution de la commande
    previous_state = ACTUATOR_STATES[room_id][actuator_type]
    if previous_state == requested_cmd:
        print(
            f"[ACTUATORS] Salle {room_id} ({actuator_type}) est déjà à l'état {requested_cmd}.",
            flush=True,
        )
    else:
        # Simule un court temps de réaction matériel (0.5 seconde)
        time.sleep(0.5)
        ACTUATOR_STATES[room_id][actuator_type] = requested_cmd
        print(
            f"[ACTUATORS] Salle {room_id} ({actuator_type}) changé : {previous_state} -> {requested_cmd}",
            flush=True,
        )

    # Renvoie systématiquement l'état réel confirmé
    publish_state(client, room_id, actuator_type, ACTUATOR_STATES[room_id][actuator_type], source=source)


def connect_with_retry(client):
    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            return
        except Exception as exc:
            print(
                f"[ACTUATORS] Broker indisponible ({MQTT_HOST}:{MQTT_PORT}) : {exc}. Nouvel essai dans 5s...",
                flush=True,
            )
            time.sleep(5)


def main():
    client = mqtt.Client(
        callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
        client_id="smartenv_actuators_simulator",
    )
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    connect_with_retry(client)

    print("[ACTUATORS] Simulateur d'actionneurs en écoute...", flush=True)
    try:
        # loop_forever gère l'écoute continue et la reconnexion automatique
        client.loop_forever()
    except KeyboardInterrupt:
        print("[ACTUATORS] Arrêt demandé par l'utilisateur.", flush=True)
    finally:
        client.disconnect()


if __name__ == "__main__":
    main()