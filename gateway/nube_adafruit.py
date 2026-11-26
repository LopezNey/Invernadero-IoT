"""
nube_adafruit.py - Conexion con la plataforma en la nube Adafruit IO por MQTT.

  - Sube la telemetria a los feeds (el dashboard la grafica en tiempo real).
  - Escucha los feeds de control (botones del dashboard) y avisa al gateway.

Topicos de Adafruit IO:  <usuario>/feeds/<feed_key>
"""
import paho.mqtt.client as mqtt

import config


class NubeAdafruit:
    def __init__(self, al_recibir_comando):
        """al_recibir_comando(feed, valor) se llama cuando el usuario toca el dashboard."""
        self.al_recibir_comando = al_recibir_comando
        self.usuario = config.AIO_USERNAME
        self.cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                                   client_id="gateway_" + config.DISPOSITIVO_ID)
        self.cliente.username_pw_set(config.AIO_USERNAME, config.AIO_KEY)
        self.cliente.on_connect = self._on_connect
        self.cliente.on_message = self._on_message

    def iniciar(self):
        self.cliente.connect(config.AIO_BROKER, config.AIO_PUERTO, keepalive=60)
        self.cliente.loop_start()   # hilo propio para red y reconexion

    def detener(self):
        self.cliente.loop_stop()
        self.cliente.disconnect()

    def _topico(self, feed):
        return "{}/feeds/{}".format(self.usuario, feed)

    # ----------------------------------------------------------- callbacks
    def _on_connect(self, cliente, userdata, flags, reason_code, properties):
        if reason_code != 0:
            print("[NUBE] Error de conexion con Adafruit IO:", reason_code)
            return
        print("[NUBE] Conectado a Adafruit IO como", self.usuario)
        for feed in config.FEEDS_CONTROL:
            cliente.subscribe(self._topico(feed))
        # Adafruit IO avisa por aqui si se supera el limite de datos por minuto
        cliente.subscribe(self.usuario + "/throttle")

    def _on_message(self, cliente, userdata, msg):
        valor = msg.payload.decode("utf-8")
        if msg.topic.endswith("/throttle"):
            print("[NUBE] AVISO de limite de Adafruit IO:", valor)
            return
        feed = msg.topic.split("/")[-1]
        self.al_recibir_comando(feed, valor)

    # ----------------------------------------------------------- publicar
    def enviar_telemetria(self, datos):
        """Publica cada valor del diccionario en su feed."""
        for campo, feed in config.FEEDS_TELEMETRIA.items():
            valor = datos.get(campo)
            if valor is not None:   # si el DHT22 fallo no se envia nada
                self.cliente.publish(self._topico(feed), valor)

    def enviar_evento(self, texto):
        self.cliente.publish(self._topico("eventos"), texto)
