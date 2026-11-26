"""
red.py - Conexion Wi-Fi y sincronizacion de hora (NTP).

Reglas aplicadas:
  #1 Wi-Fi con timeout (nunca un bucle infinito esperando la red).
  #2 NTP protegido con try/except.
"""
import network
import time
import ntptime

# MicroPython en algunos puertos cuenta el tiempo desde el 2000-01-01.
# Si es asi, sumamos la diferencia para obtener un timestamp Unix real.
_OFFSET_EPOCH = 946684800 if time.gmtime(0)[0] == 2000 else 0


def conectar_wifi(ssid, password, timeout_seg=15):
    """Conecta a Wi-Fi esperando como maximo timeout_seg. Retorna True/False."""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Conectando a Wi-Fi:", ssid)
        wlan.connect(ssid, password)
        inicio = time.time()
        while not wlan.isconnected():
            if time.time() - inicio > timeout_seg:
                print("ERROR: timeout al conectar a Wi-Fi")
                return False
            time.sleep(0.5)
    print("Wi-Fi conectado. IP:", wlan.ifconfig()[0])
    return True


def sincronizar_hora():
    """Pone el reloj interno en hora UTC usando NTP. Retorna True/False."""
    try:
        ntptime.settime()
        t = time.gmtime()
        print("Hora NTP (UTC): {}-{:02d}-{:02d} {:02d}:{:02d}".format(
            t[0], t[1], t[2], t[3], t[4]))
        return True
    except OSError as err:
        print("FALLO NTP:", err)
        return False


def timestamp_unix():
    """Segundos desde 1970-01-01 UTC (lo que espera la base de datos)."""
    return int(time.time()) + _OFFSET_EPOCH
