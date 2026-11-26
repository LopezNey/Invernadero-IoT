"""
config.py - Configuracion del gateway (corre en la PC con Python 3).

Las credenciales de Adafruit IO NO se escriben en el codigo: se leen de
variables de entorno para no subirlas a GitHub.
    Windows (PowerShell):  $env:AIO_USERNAME="usuario"; $env:AIO_KEY="aio_xxx"
    Linux / macOS:         export AIO_USERNAME=usuario AIO_KEY=aio_xxx
"""
import os

# ---------------- Broker MQTT (el mismo que usa el ESP32) --------------------
MQTT_BROKER = "broker.emqx.io"
MQTT_PUERTO = 1883

DISPOSITIVO_ID = "invernadero_01"
TOPICO_BASE = "utp/fisc/ds8/grupo1gs232/" + DISPOSITIVO_ID   # igual que en el ESP32
TOPICO_TELEMETRIA = TOPICO_BASE + "/telemetria"
TOPICO_EVENTOS = TOPICO_BASE + "/eventos"
TOPICO_CONTROL = TOPICO_BASE + "/control"

TOKEN_SECRETO = "UTP_SECURE_2026"   # se agrega a cada comando enviado al ESP32

# ---------------- Adafruit IO (plataforma en la nube) -------------------------
AIO_USERNAME = os.getenv("AIO_USERNAME", "")
AIO_KEY = os.getenv("AIO_KEY", "")
AIO_BROKER = "io.adafruit.com"
AIO_PUERTO = 1883

# Campo de la telemetria -> nombre del feed (key) en Adafruit IO
FEEDS_TELEMETRIA = {
    "temperatura": "temperatura",
    "humedad": "humedad",
    "luz": "luz",
    "humedad_suelo": "humedad-suelo",
}

# Feed de control en Adafruit IO -> comando que entiende el ESP32
FEEDS_CONTROL = {
    "control-bomba": "SET_BOMBA",
    "control-luz": "SET_LUZ",
    "control-alarma": "SET_ALARMA",
    "control-modo": "SET_MODO",
}

# Plan gratuito de Adafruit IO: maximo 30 datos por minuto.
# 4 feeds cada 15 s = 16 datos/min (dentro del limite).

# ---------------- Base de datos ------------------------------------------------
CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_BD = os.path.join(CARPETA, "invernadero.db")
RUTA_SCHEMA = os.path.join(CARPETA, "..", "sql", "schema.sql")
