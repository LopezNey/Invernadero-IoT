"""
main.py - Punto de entrada del Invernadero Inteligente (ESP32 + MicroPython).

Programacion orientada a eventos:
  - Timer de hardware  -> levanta una bandera cada PERIODO_MUESTREO_MS.  Regla #7
  - Interrupcion (IRQ) -> boton fisico alterna AUTO/MANUAL con debounce. Regla #8
  - check_msg()        -> atiende comandos MQTT sin bloquear.

Las rutinas de interrupcion SOLO cambian banderas; el trabajo pesado
(leer sensores, publicar) se hace en el bucle principal.
"""
import time
import ujson
from machine import Pin, Timer

import config
import red
from sensores import Sensores
from actuadores import Actuadores
from mqtt_cliente import ClienteMQTT
from control import Controlador

# ------------------------------------------------------------- banderas
bandera_muestreo = False
bandera_boton = False
ultimo_boton_ms = 0


def al_vencer_timer(t):
    """Callback del Timer: solo marca que toca leer sensores."""
    global bandera_muestreo
    bandera_muestreo = True


def al_presionar_boton(pin):
    """ISR del boton con filtro anti-rebote por software."""
    global bandera_boton, ultimo_boton_ms
    ahora = time.ticks_ms()
    if time.ticks_diff(ahora, ultimo_boton_ms) > config.DEBOUNCE_MS:
        ultimo_boton_ms = ahora
        bandera_boton = True


# ------------------------------------------------------------- inicializacion
print("=== Invernadero Inteligente - iniciando ===")

sensores = Sensores(config.PIN_DHT22, config.PIN_LDR, config.PIN_SUELO)
actuadores = Actuadores(config.PIN_RELE_BOMBA, config.PIN_LED_CULTIVO, config.PIN_BUZZER)

wifi_ok = red.conectar_wifi(config.WIFI_SSID, config.WIFI_PASSWORD, config.WIFI_TIMEOUT_SEG)
if wifi_ok:
    red.sincronizar_hora()

# El cliente MQTT necesita el callback, y el controlador necesita poder
# publicar eventos; por eso se crea primero el controlador con una
# funcion que usa la variable global "mqtt".
mqtt = None


def publicar_evento(tipo, detalle):
    payload = ujson.dumps({
        "device_id": config.DISPOSITIVO_ID,
        "tipo": tipo,
        "detalle": detalle,
        "timestamp": red.timestamp_unix(),
    })
    mqtt.publicar(config.TOPICO_EVENTOS, payload)


controlador = Controlador(actuadores, publicar_evento)
mqtt = ClienteMQTT(config.MQTT_BROKER, config.MQTT_PUERTO, config.TOPICO_CONTROL,
                   controlador.procesar_mensaje, config.ARCHIVO_PENDIENTES)
if wifi_ok:
    mqtt.conectar()     # callback -> connect -> subscribe, antes del bucle

# Eventos de hardware
boton = Pin(config.PIN_BOTON, Pin.IN, Pin.PULL_UP)
boton.irq(trigger=Pin.IRQ_FALLING, handler=al_presionar_boton)

timer = Timer(0)
timer.init(period=config.PERIODO_MUESTREO_MS, mode=Timer.PERIODIC, callback=al_vencer_timer)

publicar_evento("INICIO", "dispositivo encendido")
bandera_muestreo = True   # primera lectura inmediata


def leer_y_publicar():
    """Lee sensores, aplica control automatico y publica la telemetria."""
    lecturas = sensores.leer()
    controlador.control_automatico(lecturas)

    telemetria = {"device_id": config.DISPOSITIVO_ID}
    telemetria.update(lecturas)
    telemetria.update(actuadores.estado())
    telemetria["modo"] = controlador.modo
    telemetria["timestamp"] = red.timestamp_unix()

    payload = ujson.dumps(telemetria)
    print("Telemetria:", payload)
    mqtt.publicar(config.TOPICO_TELEMETRIA, payload)


# ------------------------------------------------------------- bucle principal
ultimo_reintento = time.time()

while True:
    # 1. Atender comandos de la nube (no bloquea)
    mqtt.revisar_mensajes()

    # 2. Evento del timer: toca muestrear
    if bandera_muestreo:
        bandera_muestreo = False
        leer_y_publicar()

    # 3. Evento del boton: cambiar modo
    if bandera_boton:
        bandera_boton = False
        controlador.alternar_modo("boton")

    # 4. Reconexion cada 10 s si se perdio la red o el broker
    if not mqtt.conectado and time.time() - ultimo_reintento > 10:
        ultimo_reintento = time.time()
        if red.conectar_wifi(config.WIFI_SSID, config.WIFI_PASSWORD, 5):
            mqtt.conectar()

    time.sleep_ms(50)   # pausa minima para no saturar la CPU
