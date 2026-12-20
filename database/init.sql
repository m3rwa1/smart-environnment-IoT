-- ============================================================
-- Script d'initialisation de la base smart_environment
-- ============================================================

-- 1. Table des salles et de leurs seuils personnalisés
CREATE TABLE IF NOT EXISTS rooms (
    room_id VARCHAR(10) PRIMARY KEY,
    room_name VARCHAR(100) NOT NULL,
    room_type VARCHAR(50) NOT NULL,
    temp_warn DOUBLE PRECISION NOT NULL,
    temp_crit DOUBLE PRECISION NOT NULL,
    co2_warn INTEGER NOT NULL,
    co2_crit INTEGER NOT NULL,
    hum_min DOUBLE PRECISION NOT NULL,
    hum_max DOUBLE PRECISION NOT NULL
);

-- Insertion des 3 salles obligatoires (sans doublon si déjà présentes)
INSERT INTO rooms (room_id, room_name, room_type, temp_warn, temp_crit, co2_warn, co2_crit, hum_min, hum_max)
VALUES
    ('101', 'Salle 101 - Salle de cours', 'classroom', 25.0, 28.0, 900, 1200, 30.0, 65.0),
    ('102', 'Salle 102 - Laboratoire informatique', 'computer_lab', 24.0, 26.5, 850, 1100, 30.0, 60.0),
    ('103', 'Salle 103 - Bureau administratif', 'office', 25.5, 28.5, 950, 1300, 30.0, 65.0)
ON CONFLICT (room_id) DO NOTHING;

-- 2. Table des mesures environnementales (télémétrie)
CREATE TABLE IF NOT EXISTS measurements (
    id SERIAL PRIMARY KEY,
    room_id VARCHAR(10) NOT NULL REFERENCES rooms(room_id),
    device_id VARCHAR(50) NOT NULL,
    temperature DOUBLE PRECISION NOT NULL,
    humidity DOUBLE PRECISION NOT NULL,
    co2 INTEGER NOT NULL,
    occupied BOOLEAN NOT NULL DEFAULT FALSE,
    room_state VARCHAR(20) NOT NULL, -- 'normal', 'attention', 'critique'
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_measurements_room_time
    ON measurements (room_id, recorded_at DESC);

-- 3. Table des alertes déclenchées
CREATE TABLE IF NOT EXISTS alerts (
    id SERIAL PRIMARY KEY,
    room_id VARCHAR(10) NOT NULL REFERENCES rooms(room_id),
    metric VARCHAR(30) NOT NULL,       -- 'co2', 'temperature', 'humidity'
    severity VARCHAR(20) NOT NULL,     -- 'attention', 'critique'
    measured_value DOUBLE PRECISION NOT NULL,
    threshold_value DOUBLE PRECISION NOT NULL,
    message TEXT NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_alerts_room_time
    ON alerts (room_id, created_at DESC);

-- 4. Table des commandes envoyées aux actionneurs
CREATE TABLE IF NOT EXISTS commands (
    id SERIAL PRIMARY KEY,
    room_id VARCHAR(10) NOT NULL REFERENCES rooms(room_id),
    actuator_type VARCHAR(30) NOT NULL, -- 'ventilation', 'hvac'
    command_value VARCHAR(20) NOT NULL, -- 'ON', 'OFF', 'COOL', 'HEAT'
    source VARCHAR(20) NOT NULL,        -- 'AUTO', 'MANUAL'
    reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_commands_room_time
    ON commands (room_id, created_at DESC);

-- 5. Table des états réels renvoyés par les actionneurs
CREATE TABLE IF NOT EXISTS actuator_states (
    id SERIAL PRIMARY KEY,
    room_id VARCHAR(10) NOT NULL REFERENCES rooms(room_id),
    actuator_type VARCHAR(30) NOT NULL, -- 'ventilation', 'hvac'
    state VARCHAR(20) NOT NULL,         -- 'ON', 'OFF', 'COOL', 'HEAT'
    mode VARCHAR(20) NOT NULL DEFAULT 'AUTO',
    reported_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_actuator_states_room_time
    ON actuator_states (room_id, actuator_type, reported_at DESC);