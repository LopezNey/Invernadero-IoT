"""
mqtt_cliente.py - Cliente MQTT del dispositivo con Store & Forward.

Reglas aplicadas:
  #5  CLIENT_ID unico a partir del ID fisico del chip.
  #6  set_callback -> connect -> subscribe ANTES del while True.
  #13 Si publicar falla, el mensaje se guarda en flash y se reenvia luego.
"""
import machine
import ubinascii
from umqtt.simple import MQTTClient


class ClienteMQTT:
    def __init__(self, broker, puerto, topico_control, callback, archivo_pendientes):
        # ID unico: dos dispositivos con el mismo ID se expulsan del broker
        self.client_id = "utp_esp32_" + ubinascii.hexlify(machine.unique_id()).decode()
        self.topico_control = topico_control
        self.callback = callback
        self.archivo_pendientes = archivo_pendientes
        self.conectado = False
        # keepalive=60: como publicamos cada 15 s, el broker siempre ve actividad
        self.cliente = MQTTClient(self.client_id, broker, port=puerto, keepalive=60)

    def conectar(self):
        """Secuencia correcta: callback -> connect -> subscribe."""
        try:
            self.cliente.set_callback(self.callback)
            self.cliente.connect()
            self.cliente.subscribe(self.topico_control)
            self.conectado = True
            print("MQTT conectado como", self.client_id)
            print("Suscrito a", self.topico_control)
            self.reenviar_pendientes()
        except OSError as err:
            self.conectado = False
            print("Error de conexion MQTT:", err)
        return self.conectado

    def revisar_mensajes(self):
        """No bloqueante: atiende un mensaje entrante si lo hay."""
        if not self.conectado:
            return
        try:
            self.cliente.check_msg()
        except OSError:
            print("Conexion MQTT perdida")
            self.conectado = False

    def publicar(self, topico, payload_json):
        """Publica; si no hay red guarda en flash (Store & Forward)."""
        if self.conectado:
            try:
                self.cliente.publish(topico, payload_json)
                return True
            except OSError:
                print("Fallo al publicar, se activa Store & Forward")
                self.conectado = False
        self._guardar_pendiente(topico, payload_json)
        return False

    def _guardar_pendiente(self, topico, payload_json):
        try:
            with open(self.archivo_pendientes, "a") as f:
                f.write(topico + "|" + payload_json + "\n")
        except OSError as err:
            print("No se pudo guardar en flash:", err)

    def reenviar_pendientes(self):
        """Envia lo que quedo guardado mientras no habia conexion."""
        try:
            with open(self.archivo_pendientes) as f:
                lineas = f.readlines()
        except OSError:
            return  # no hay archivo = no hay pendientes

        enviados = 0
        for linea in lineas:
            if "|" not in linea:
                continue  # linea vacia o danada
            topico, payload = linea.strip().split("|", 1)
            self.cliente.publish(topico, payload)
            enviados += 1

        # Se vacia el archivo una vez reenviado todo
        open(self.archivo_pendientes, "w").close()
        print("Store & Forward: reenviados", enviados, "mensajes")
