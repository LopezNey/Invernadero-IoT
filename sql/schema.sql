-- =====================================================================
-- schema.sql - Base de datos del Invernadero Inteligente (SQLite)
-- Se ejecuta automaticamente al iniciar el gateway (database.py).
-- Timestamps en segundos Unix (UTC).
-- =====================================================================

-- Lecturas de sensores + estado de actuadores en cada muestreo
CREATE TABLE IF NOT EXISTS lecturas (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    dispositivo_id  TEXT    NOT NULL,
    temperatura     REAL,               -- grados C (NULL si fallo el DHT22)
    humedad         REAL,               -- % humedad relativa del aire
    luz             REAL    NOT NULL,   -- % de luz
    humedad_suelo   REAL    NOT NULL,   -- % humedad del suelo
    bomba           INTEGER NOT NULL,   -- 1 encendida / 0 apagada
    luz_cultivo     INTEGER NOT NULL,
    alarma          INTEGER NOT NULL,
    modo            TEXT    NOT NULL,   -- AUTO / MANUAL
    ts_dispositivo  INTEGER NOT NULL,   -- cuando se midio (reloj NTP del ESP32)
    ts_registro     INTEGER NOT NULL    -- cuando llego al gateway
);

-- Eventos reportados por el dispositivo (riego, alarmas, comandos ejecutados...)
CREATE TABLE IF NOT EXISTS eventos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    dispositivo_id  TEXT    NOT NULL,
    tipo            TEXT    NOT NULL,
    detalle         TEXT,
    ts_dispositivo  INTEGER NOT NULL,
    ts_registro     INTEGER NOT NULL
);

-- Comandos enviados desde la nube hacia el dispositivo
CREATE TABLE IF NOT EXISTS comandos (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    origen          TEXT    NOT NULL,   -- ej. adafruit_io
    feed            TEXT    NOT NULL,   -- feed que lo origino
    comando         TEXT    NOT NULL,   -- SET_BOMBA, SET_LUZ, SET_ALARMA, SET_MODO
    valor           TEXT    NOT NULL,
    ts_registro     INTEGER NOT NULL
);

-- Indices para acelerar las consultas de historicos por fecha
CREATE INDEX IF NOT EXISTS idx_lecturas_ts ON lecturas (ts_dispositivo);
CREATE INDEX IF NOT EXISTS idx_eventos_ts  ON eventos  (ts_dispositivo);
