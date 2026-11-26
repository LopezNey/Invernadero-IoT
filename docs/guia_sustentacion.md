# Guía de Sustentación (50 % de la nota)

## Demo sugerida (5–7 min)

1. **Arquitectura (1 min):** mostrar `docs/img/arquitectura.png`. Frase clave: *"El ESP32 mide y
   decide localmente, MQTT transporta, el gateway persiste en SQLite y Adafruit IO visualiza y
   controla."*
2. **Arranque en Wokwi:** ▶ y señalar en consola: Wi-Fi → NTP → MQTT conectado → suscrito → telemetría.
3. **Gateway:** `python gateway.py` mostrando las líneas `[DATO]` llegando.
4. **Control automático:** bajar el potenciómetro (<30 %) → el relé se activa y aparece `RIEGO_ON`.
   Subir la temperatura del DHT22 a 40 °C → suena el buzzer.
5. **Control remoto:** en el dashboard apagar el toggle *Bomba* → el relé se apaga en Wokwi y el
   modo pasa a MANUAL. Encender el toggle *Modo* → vuelve a AUTO.
6. **Botón físico:** presionarlo (o la tecla `M` en Wokwi) → `CAMBIO_MODO (boton)`.
7. **Históricos:** `python consultas.py lecturas`, `promedios`, `comandos`.
8. **Seguridad (opcional):** desde <http://www.emqx.io/online-mqtt-client> publicar en `.../control`
   un comando sin token → `ACCESO_DENEGADO` en eventos.

## Preguntas probables y respuestas cortas

**¿Por qué MQTT y no HTTP?**
Es ligero (cabecera de 2 bytes), mantiene una conexión abierta y usa publicar/suscribir, así el
dispositivo recibe comandos sin preguntar constantemente al servidor.

**¿Qué es el broker?**
El intermediario que recibe mensajes en un tópico y los entrega a todos los suscritos. El ESP32 y el
gateway nunca se hablan directamente.

**¿Por qué el CLIENT_ID se arma con `machine.unique_id()`?**
Si dos clientes usan el mismo ID, el broker desconecta al anterior y quedan expulsándose en bucle.
El ID del chip es único.

**¿Por qué un Timer y no `time.sleep(15)`?**
Con `sleep` el ESP32 queda "sordo" 15 s: no atiende comandos ni el botón. El Timer solo levanta una
bandera y el bucle sigue revisando MQTT cada 50 ms.

**¿Por qué la ISR del botón solo cambia una bandera?**
Las interrupciones deben ser rápidas, sin asignar memoria ni hacer `print`/red. El trabajo pesado
se hace en el bucle principal.

**¿Qué es el debounce?**
Un botón mecánico rebota y genera varias interrupciones en milisegundos. Ignoramos pulsos que
llegan antes de 250 ms del anterior.

**¿Qué pasa si se cae el Wi-Fi?**
`publicar()` falla, el JSON se guarda en `pendientes.txt` (Store & Forward). El bucle reintenta
cada 10 s y, al reconectar, reenvía lo pendiente. No se pierden datos.

**¿Por qué dos timestamps en la BD?**
`ts_dispositivo` es cuándo se midió (NTP); `ts_registro` cuándo llegó. Con Store & Forward pueden
diferir minutos, y así se conserva la hora real de la medición.

**¿Para qué sirve `_OFFSET_EPOCH` en `red.py`?**
Algunos firmwares de MicroPython cuentan los segundos desde el año 2000 y no desde 1970. Se suma la
diferencia (946 684 800 s) para que el gateway reciba un timestamp Unix estándar.

**¿Por qué histéresis en el riego (30 % / 60 %)?**
Con un solo umbral, si el suelo oscila en 30 % el relé se prendería y apagaría cada ciclo y se
dañaría. Con dos umbrales riega hasta que el suelo quede bien húmedo.

**¿Por qué un comando manual pasa el sistema a MANUAL?**
Si siguiera en AUTO, el control automático deshacería la orden del usuario en el siguiente ciclo.

**¿Cómo se protegen los comandos?**
Cada JSON trae `auth_token`. Si no coincide no se acciona nada, se registra en `auditoria.log` y se
avisa con un evento. Limitación: el broker público no usa TLS; en producción se usaría 8883 + TLS.

**¿Por qué el LDR invierte el porcentaje?**
En el módulo de Wokwi, a más luz el voltaje en AO baja; por eso `100 - lectura`.

**¿Por qué `ADC.ATTN_11DB`?**
Sin atenuación el ADC del ESP32 solo mide hasta ~1 V. Con 11 dB lee el rango completo 0–3.3 V.

**¿Por qué el buzzer usa PWM?**
Un buzzer pasivo necesita una señal que oscile para sonar; PWM genera 1 kHz con duty 50 %.

**¿Qué hace `row_factory = sqlite3.Row`?**
Permite leer columnas por nombre (`fila["temperatura"]`) en vez de por posición.

**¿Por qué las consultas usan `?` y no f-strings?**
Consultas parametrizadas: evitan inyección SQL y manejan bien los tipos.

**¿Por qué Adafruit IO y no ThingSpeak?**
Adafruit IO trae toggles en el dashboard que publican directamente en un feed por MQTT, lo que
resuelve el control descendente sin programar nada extra. ThingSpeak necesitaría TalkBack o HTTP.

**¿Por qué el gateway usa `loop_start()`?**
Paho maneja la red y la reconexión en un hilo propio; el programa principal queda libre.

**¿Cuál es el límite de Adafruit IO?**
30 datos/minuto en el plan gratis. Usamos 4 feeds cada 15 s = 16/min. Si se excede, Adafruit avisa
en `<usuario>/throttle` y el gateway lo imprime.

## Reparto sugerido para que todos expongan
- Integrante 1: arquitectura, MQTT y tópicos.
- Integrante 2: sensores/actuadores, circuito y código del ESP32 (Timer, IRQ).
- Integrante 3: gateway, base de datos y consultas.
- Integrante 4: Adafruit IO, seguridad y Store & Forward.
