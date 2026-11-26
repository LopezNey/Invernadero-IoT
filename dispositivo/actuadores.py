"""
actuadores.py - Control de los 3 actuadores del invernadero.

  - Rele  -> bomba de riego
  - LED   -> luz artificial de cultivo
  - Buzzer (PWM) -> alarma de temperatura alta
"""
from machine import Pin, PWM


class Actuadores:
    def __init__(self, pin_rele, pin_led, pin_buzzer):
        self.rele = Pin(pin_rele, Pin.OUT, value=0)
        self.led = Pin(pin_led, Pin.OUT, value=0)
        self.buzzer = PWM(Pin(pin_buzzer))
        self.buzzer.freq(1000)       # tono de 1 kHz
        self.buzzer.duty_u16(0)      # inicia en silencio
        self._alarma = 0

    def set_bomba(self, encendido):
        self.rele.value(1 if encendido else 0)

    def set_luz(self, encendido):
        self.led.value(1 if encendido else 0)

    def set_alarma(self, encendido):
        # duty 50 % = suena, duty 0 = silencio
        self._alarma = 1 if encendido else 0
        self.buzzer.duty_u16(32768 if encendido else 0)

    def estado(self):
        """Estado actual de cada actuador (1 = encendido, 0 = apagado)."""
        return {
            "bomba": self.rele.value(),
            "luz_cultivo": self.led.value(),
            "alarma": self._alarma,
        }
