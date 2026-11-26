"""
sensores.py - Lectura de los 3 sensores del invernadero.

  - DHT22 (digital): temperatura y humedad del aire.
  - LDR / fotoresistor (analogico): nivel de luz.
  - Potenciometro (analogico): simula un sensor de humedad del suelo,
    porque Wokwi no trae sensor de suelo.
"""
from machine import Pin, ADC
import dht


def _a_porcentaje(valor_u16):
    """Convierte una lectura ADC de 16 bits (0-65535) a 0-100 %."""
    return round(valor_u16 * 100 / 65535, 1)


class Sensores:
    def __init__(self, pin_dht, pin_ldr, pin_suelo):
        self.dht = dht.DHT22(Pin(pin_dht))

        # ATTN_11DB permite leer el rango completo 0 - 3.3 V en el ESP32
        self.ldr = ADC(Pin(pin_ldr))
        self.ldr.atten(ADC.ATTN_11DB)
        self.suelo = ADC(Pin(pin_suelo))
        self.suelo.atten(ADC.ATTN_11DB)

    def leer_luz(self):
        # En el modulo LDR de Wokwi, mas luz = MENOS voltaje en AO,
        # por eso se invierte el porcentaje.
        return round(100 - _a_porcentaje(self.ldr.read_u16()), 1)

    def leer_suelo(self):
        return _a_porcentaje(self.suelo.read_u16())

    def leer(self):
        """Retorna un diccionario con todas las lecturas.
        Si el DHT22 falla, temperatura/humedad quedan en None (no se cae)."""
        try:
            self.dht.measure()
            temperatura = round(self.dht.temperature(), 1)
            humedad = round(self.dht.humidity(), 1)
        except OSError as err:
            print("ERROR leyendo DHT22:", err)
            temperatura = None
            humedad = None

        return {
            "temperatura": temperatura,
            "humedad": humedad,
            "luz": self.leer_luz(),
            "humedad_suelo": self.leer_suelo(),
        }
