"""
control.py - Logica de negocio del invernadero.

  - Procesa comandos remotos (MQTT) validando el token.   Reglas #4 y #11
  - Registra intentos no autorizados en un log local.     Regla #12
  - Ejecuta el control automatico segun los umbrales.

Modos de operacion:
  AUTO   -> el dispositivo decide segun los sensores.
  MANUAL -> solo obedece comandos remotos. Cualquier comando a un
            actuador pasa el sistema a MANUAL para que el modo
            automatico no lo deshaga en el siguiente ciclo.
"""
import ujson
import config
from red import timestamp_unix


class Controlador:
    def __init__(self, actuadores, publicar_evento):
        self.act = actuadores
        self.publicar_evento = publicar_evento   # funcion(tipo, detalle)
        self.modo = "AUTO"

        # Tabla de comandos -> funcion que lo ejecuta
        self.comandos = {
            "SET_BOMBA": self.act.set_bomba,
            "SET_LUZ": self.act.set_luz,
            "SET_ALARMA": self.act.set_alarma,
        }

    # ------------------------------------------------------------------ modo
    def cambiar_modo(self, nuevo_modo, origen):
        if nuevo_modo not in ("AUTO", "MANUAL") or nuevo_modo == self.modo:
            return
        self.modo = nuevo_modo
        print("Modo cambiado a", nuevo_modo, "por", origen)
        self.publicar_evento("CAMBIO_MODO", "{} ({})".format(nuevo_modo, origen))

    def alternar_modo(self, origen):
        self.cambiar_modo("MANUAL" if self.modo == "AUTO" else "AUTO", origen)

    # ------------------------------------------------- comandos desde la nube
    def procesar_mensaje(self, topic, msg):
        """Callback de MQTT. topic y msg llegan como bytes."""
        try:
            texto = msg.decode("utf-8")
            print("Comando recibido:", texto)
            comando = ujson.loads(texto)

            if comando.get("auth_token") != config.TOKEN_SECRETO:
                self._registrar_auditoria(topic.decode(), "token invalido")
                self.publicar_evento("ACCESO_DENEGADO", "token invalido")
                return

            accion = comando.get("cmd")
            valor = comando.get("val")

            if accion == "SET_MODO":
                self.cambiar_modo(str(valor).upper(), "nube")
            elif accion in self.comandos:
                self.cambiar_modo("MANUAL", "nube")
                encendido = int(valor) == 1
                self.comandos[accion](encendido)
                self.publicar_evento("COMANDO_EJECUTADO",
                                     "{}={}".format(accion, 1 if encendido else 0))
            else:
                self.publicar_evento("COMANDO_DESCONOCIDO", str(accion))

        except (ValueError, KeyError, AttributeError, TypeError) as err:
            print("Mensaje MQTT invalido:", err)
            self.publicar_evento("MENSAJE_INVALIDO", str(err))

    # ------------------------------------------------- control automatico
    def control_automatico(self, lecturas):
        """Decide el estado de los actuadores segun los sensores (solo en AUTO)."""
        if self.modo != "AUTO":
            return

        estado = self.act.estado()

        # Riego con histeresis: enciende si esta seco, apaga si ya esta humedo
        suelo = lecturas["humedad_suelo"]
        if suelo < config.SUELO_SECO_PCT and not estado["bomba"]:
            self.act.set_bomba(True)
            self.publicar_evento("RIEGO_ON", "suelo={}%".format(suelo))
        elif suelo > config.SUELO_HUMEDO_PCT and estado["bomba"]:
            self.act.set_bomba(False)
            self.publicar_evento("RIEGO_OFF", "suelo={}%".format(suelo))

        # Luz artificial cuando hay poca luz natural
        luz_baja = lecturas["luz"] < config.LUZ_BAJA_PCT
        if luz_baja != bool(estado["luz_cultivo"]):
            self.act.set_luz(luz_baja)
            self.publicar_evento("LUZ_ON" if luz_baja else "LUZ_OFF",
                                 "luz={}%".format(lecturas["luz"]))

        # Alarma por temperatura alta (si el DHT22 fallo, no se toca)
        temp = lecturas["temperatura"]
        if temp is not None:
            caliente = temp > config.TEMP_ALARMA_C
            if caliente != bool(estado["alarma"]):
                self.act.set_alarma(caliente)
                self.publicar_evento("ALARMA_ON" if caliente else "ALARMA_OFF",
                                     "temp={}C".format(temp))

    # ------------------------------------------------- auditoria local
    def _registrar_auditoria(self, origen, motivo):
        linea = "{} | ORIGEN: {} | MOTIVO: {}\n".format(timestamp_unix(), origen, motivo)
        print("ACCESO DENEGADO:", motivo)
        try:
            with open(config.ARCHIVO_AUDITORIA, "a") as f:
                f.write(linea)
        except OSError as err:
            print("No se pudo escribir la auditoria:", err)
