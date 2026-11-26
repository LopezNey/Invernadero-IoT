"""
gateway.py - Puente entre el ESP32, la base de datos y la nube.

Flujo ascendente  (dispositivo -> nube):
    ESP32 --MQTT--> broker EMQX --> gateway --> SQLite
                                           \\-> Adafruit IO (dashboard)

Flujo descendente (nube -> dispositivo):
    Dashboard Adafruit IO --> gateway (agrega token, registra en SQLite)
                         --> broker EMQX --> ESP32 (ejecuta el comando)

Ejecutar:  python gateway.py
"""
import json
import time

import paho.mqtt.client as mqtt

import config
import database
from nube_adafruit import NubeAdafruit


class Gateway:
    def __init__(self):
        database.inicializar()
        self.nube = NubeAdafruit(self.enviar_comando_al_dispositivo)
        self.broker = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                  client_id="gateway_pc_" + config.DISPOSITIVO_ID)
        self.broker.on_connect = self._on_connect
        self.broker.on_message = self._on_message

    def iniciar(self):
        self.nube.iniciar()
        self.broker.connect(config.MQTT_BROKER, config.MQTT_PUERTO, keepalive=60)
        self.broker.loop_start()

    def detener(self):
        self.broker.loop_stop()
        self.broker.disconnect()
        self.nube.detener()

    # ------------------------------------------------- broker EMQX (ESP32)
    def _on_connect(self, cliente, userdata, flags, reason_code, properties):
        print("[BROKER] Conectado a", config.MQTT_BROKER, "-", reason_code)
        cliente.subscribe(config.TOPICO_TELEMETRIA)
        cliente.subscribe(config.TOPICO_EVENTOS)

    def _on_message(self, cliente, userdata, msg):
        try:
            datos = json.loads(msg.payload.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as err:
            print("[BROKER] Mensaje invalido descartado:", err)
            return

        try:
            if msg.topic == config.TOPICO_TELEMETRIA:
                self.procesar_telemetria(datos)
            elif msg.topic == config.TOPICO_EVENTOS:
                self.procesar_evento(datos)
        except KeyError as err:
            print("[BROKER] Falta el campo", err, "en", datos)

    def procesar_telemetria(self, datos):
        database.guardar_lectura(datos)
        self.nube.enviar_telemetria(datos)
        print("[DATO] T={temperatura}C H={humedad}% Luz={luz}% Suelo={humedad_suelo}% "
              "Bomba={bomba} Luz={luz_cultivo} Alarma={alarma} Modo={modo}".format(**datos))

    def procesar_evento(self, datos):
        database.guardar_evento(datos)
        texto = "{}: {}".format(datos["tipo"], datos.get("detalle", ""))
        self.nube.enviar_evento(texto)
        print("[EVENTO]", texto)

    # ------------------------------------------------- comandos desde la nube
    def enviar_comando_al_dispositivo(self, feed, valor):
        """Traduce un boton del dashboard a un comando JSON para el ESP32."""
        comando = config.FEEDS_CONTROL.get(feed)
        if comando is None:
            return

        encendido = valor.strip().upper() in ("ON", "1", "TRUE", "AUTO")
        if comando == "SET_MODO":
            val = "AUTO" if encendido else "MANUAL"
        else:
            val = 1 if encendido else 0

        payload = json.dumps({"auth_token": config.TOKEN_SECRETO,
                              "cmd": comando, "val": val})
        self.broker.publish(config.TOPICO_CONTROL, payload)
        database.guardar_comando("adafruit_io", feed, comando, val)
        print("[COMANDO] {} = {} enviado al dispositivo".format(comando, val))


if __name__ == "__main__":
    if not config.AIO_USERNAME or not config.AIO_KEY:
        print("Falta definir AIO_USERNAME y AIO_KEY (ver README).")
        raise SystemExit(1)

    gateway = Gateway()
    gateway.iniciar()
    print("Gateway en ejecucion. Ctrl+C para salir.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nCerrando gateway...")
        gateway.detener()
