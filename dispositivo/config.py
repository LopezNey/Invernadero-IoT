"""
config.py - Configuracion central del dispositivo (ESP32 en Wokwi).

Todos los valores "magicos" del proyecto viven aqui: red, broker MQTT,
topicos, pines GPIO y umbrales de control. Asi el resto de modulos no
tiene numeros sueltos y es facil adaptar el proyecto.
"""

# ---------------- Red Wi-Fi (Wokwi ofrece una red virtual abierta) -----------
WIFI_SSID = "Wokwi-GUEST"
WIFI_PASSWORD = ""
WIFI_TIMEOUT_SEG = 15

# ---------------- Broker MQTT publico (EMQX Cloud gratuito) -------------------
MQTT_BROKER = "broker.emqx.io"
MQTT_PUERTO = 1883

# Identificador logico del invernadero
DISPOSITIVO_ID = "invernadero_01"

# Taxonomia jerarquica: institucion/facultad/curso/dispositivo/tipo
# IMPORTANTE: el broker es publico. Cambiar "grupo1gs232" por algo propio
# para no mezclar trafico con otros grupos. Debe coincidir con el gateway.
TOPICO_BASE = "utp/fisc/ds8/grupo1gs232/" + DISPOSITIVO_ID
TOPICO_TELEMETRIA = TOPICO_BASE + "/telemetria"   # dispositivo -> nube
TOPICO_EVENTOS = TOPICO_BASE + "/eventos"         # dispositivo -> nube
TOPICO_CONTROL = TOPICO_BASE + "/control"         # nube -> dispositivo

# Token que debe venir en cada comando remoto (Regla #11)
TOKEN_SECRETO = "UTP_SECURE_2026"

# ---------------- Pines GPIO del ESP32 ---------------------------------------
PIN_DHT22 = 15        # Sensor de temperatura y humedad del aire (digital)
PIN_LDR = 34          # Sensor de luz (salida analogica AO) - ADC1
PIN_SUELO = 35        # Potenciometro que simula humedad del suelo - ADC1
PIN_BOTON = 14        # Boton para alternar modo AUTO / MANUAL (IRQ)

PIN_RELE_BOMBA = 26   # Rele que activa la bomba de riego
PIN_LED_CULTIVO = 27  # LED que representa la luz artificial de cultivo
PIN_BUZZER = 25       # Buzzer de alarma por temperatura alta

# ---------------- Tiempos ------------------------------------------------------
PERIODO_MUESTREO_MS = 15000   # Lectura + publicacion cada 15 s
DEBOUNCE_MS = 250             # Filtro anti-rebote del boton

# ---------------- Umbrales del control automatico ------------------------------
SUELO_SECO_PCT = 30      # Debajo de esto se riega
SUELO_HUMEDO_PCT = 60    # Arriba de esto se apaga el riego (histeresis)
LUZ_BAJA_PCT = 30        # Debajo de esto se enciende la luz de cultivo
TEMP_ALARMA_C = 35.0     # Arriba de esto suena la alarma

# ---------------- Archivos locales (memoria flash del ESP32) ------------------
ARCHIVO_PENDIENTES = "pendientes.txt"   # Store & Forward (Regla #13)
ARCHIVO_AUDITORIA = "auditoria.log"     # Log de seguridad (Regla #12)
