# 🌱 Invernadero Inteligente – Sistema IoT de Monitoreo y Control

**Parcial #2 – Desarrollo de Software VIII (IoT y Sistemas Embebidos)**
Universidad Tecnológica de Panamá · FISC · Grupo 1GS-232

**Integrantes:**
- Einer González
- Martin Torres
- Neishany López
- Maria Gonzalez

---

## 1. ¿Qué hace el sistema?

Un ESP32 simulado en **Wokwi** monitorea un invernadero y controla riego, iluminación y una alarma.
Los datos viajan por **MQTT** a un **gateway en Python** que los guarda en **SQLite** y los envía a
**Adafruit IO**, donde un dashboard los grafica en tiempo real. Desde ese mismo dashboard se
pueden enviar comandos de vuelta al dispositivo (control bidireccional).

| Requisito del parcial | Cómo se cumple |
|---|---|
| ≥ 2 sensores | DHT22 (temperatura y humedad del aire), LDR (luz), potenciómetro (simula humedad del suelo), botón |
| ≥ 2 actuadores | Relé (bomba de riego), LED (luz de cultivo), buzzer (alarma) |
| Python modular y documentado | 6 módulos en el ESP32 + 5 en el gateway, cada uno con docstrings |
| GPIO con librerías apropiadas | `machine.Pin`, `ADC`, `PWM`, `Timer`, `dht` |
| Lectura en tiempo real | Timer de hardware cada 15 s |
| Cliente MQTT en el dispositivo | `umqtt.simple` contra **EMQX** (`broker.emqx.io`) |
| Base de datos | SQLite: tablas `lecturas`, `eventos`, `comandos` con timestamp + consultas de históricos |
| Plataforma en la nube | **Adafruit IO**: dashboard en tiempo real + toggles que envían comandos |
| Programación orientada a eventos | `Timer` (muestreo), `Pin.irq` (botón), callback MQTT |

## 2. Arquitectura

![Arquitectura](docs/img/arquitectura.png)

Detalle de capas, tópicos, formato de mensajes y configuración de la nube en
[`docs/arquitectura.md`](docs/arquitectura.md). Flujo de datos: [`docs/img/flujo_datos.png`](docs/img/flujo_datos.png).

## 3. Estructura del repositorio

```
invernadero-iot/
├── dispositivo/            # Código MicroPython que corre en el ESP32 (Wokwi)
│   ├── main.py             # Punto de entrada: Timer, IRQ y bucle principal
│   ├── config.py           # Pines, tópicos, umbrales, token
│   ├── red.py              # Wi-Fi con timeout + hora NTP
│   ├── sensores.py         # DHT22, LDR, humedad de suelo
│   ├── actuadores.py       # Relé, LED, buzzer
│   ├── control.py          # Comandos remotos (token) + control automático
│   └── mqtt_cliente.py     # Cliente MQTT + Store & Forward
├── gateway/                # Corre en la PC con Python 3
│   ├── gateway.py          # Puente ESP32 <-> SQLite <-> Adafruit IO
│   ├── nube_adafruit.py    # Conexión MQTT con Adafruit IO
│   ├── database.py         # Inserciones y consultas SQLite
│   ├── consultas.py        # Consulta de históricos por terminal
│   └── config.py           # Broker, feeds, credenciales (variables de entorno)
├── sql/
│   ├── schema.sql          # Creación de tablas e índices
│   └── consultas.sql       # Consultas de históricos
├── wokwi/diagram.json      # Circuito de Wokwi
├── docs/                   # Arquitectura, flujo de datos, guía de sustentación
└── requirements.txt
```

## 4. Circuito (ESP32 DevKit C v4)

| Componente | Pin ESP32 | Función |
|---|---|---|
| DHT22 (SDA) | GPIO 15 | Temperatura y humedad del aire |
| Fotoresistor (AO) | GPIO 34 (ADC) | Nivel de luz |
| Potenciómetro (SIG) | GPIO 35 (ADC) | Simula humedad del suelo |
| Botón | GPIO 14 → GND | Alterna AUTO/MANUAL (IRQ, pull-up) |
| Relé (IN) | GPIO 26 | Bomba de riego |
| LED + 220 Ω | GPIO 27 | Luz artificial de cultivo |
| Buzzer | GPIO 25 (PWM) | Alarma por temperatura alta |

![Circuito en Wokwi](docs/img/circuito_wokwi.png)

## 5. Puesta en marcha

### 5.1 Adafruit IO (nube)
1. Crear cuenta gratis en <https://io.adafruit.com> y copiar **Username** y **Active Key** (ícono de llave).
2. Crear los feeds y el dashboard como se describe en [`docs/arquitectura.md`](docs/arquitectura.md#4-configuración-de-la-plataforma-cloud-adafruit-io).

### 5.2 Simulación en Wokwi
**Proyecto en línea:** <https://wokwi.com/projects/481450298071583745> · **Zip exportado:** [`wokwi/invernadero_wokwi.zip`](wokwi/invernadero_wokwi.zip)

Para armarlo desde cero:

1. Abrir <https://wokwi.com> → **New Project** → **ESP32** → **MicroPython**.
2. Reemplazar `diagram.json` por el de `wokwi/diagram.json`.
3. Crear en Wokwi los archivos de `dispositivo/` con el mismo nombre (`main.py`, `config.py`, etc.).
4. Presionar ▶. En la consola debe verse: Wi-Fi conectado → hora NTP → MQTT conectado → telemetría.
5. Mover el potenciómetro, el slider de luz del LDR y la temperatura del DHT22 para probar el control automático.
6. Exportar el proyecto: menú **⋯ → Download project (zip)** y guardarlo en `wokwi/`.

> ⚠️ El broker es público. Si otro grupo usa los mismos tópicos se mezclan los datos: cambiar
> `grupo1gs232` en `TOPICO_BASE` en **ambos** `config.py` (dispositivo y gateway).

### 5.3 Gateway (PC, con Thonny)
El gateway se corre desde **Thonny**, que ya trae su propio Python. Abajo a la derecha de Thonny debe decir **Python 3 local**.

1. **Instalar la librería (solo la primera vez):** Herramientas → Gestionar paquetes → buscar `paho-mqtt` → Instalar.
2. **Credenciales:** en `gateway/config.py` escribir el Username y la Active Key de Adafruit IO (io.adafruit.com → ícono de llave amarilla):
   ```python
   AIO_USERNAME = os.getenv("AIO_USERNAME", "tu_usuario")
   AIO_KEY = os.getenv("AIO_KEY", "aio_xxxxx")
   ```
3. **Ejecutar:** abrir `gateway/gateway.py` y presionar Play (F5). STOP lo detiene.
4. Con el gateway corriendo, dar Play en Wokwi. Cada 15 s aparece una línea `[DATO]` en la consola.

La base `gateway/invernadero.db` se crea sola la primera vez.

> ⚠️ Antes de subir a GitHub, dejar `AIO_USERNAME` y `AIO_KEY` en `""` en `config.py`.

![Consola del gateway](docs/img/consola_gateway.png)

### 5.4 Consultar históricos
Thonny ejecuta un programa a la vez: detener el gateway antes (los datos quedan guardados).

1. Visualizar → **Parámetros de ejecución del programa** (aparece una caja de texto arriba del editor).
2. Abrir `gateway/consultas.py`.
3. Escribir la consulta en la caja y presionar Play:

| Parámetro | Resultado |
|---|---|
| `lecturas` / `lecturas -n 50` | Últimas lecturas de sensores |
| `eventos` | Riego, luz, alarma, cambios de modo, comandos ejecutados |
| `comandos` | Comandos enviados desde el dashboard |
| `promedios` / `promedios --horas 6` | Promedio, mínimo y máximo por hora |
| `rango "2026-11-25 19:00" "2026-11-25 20:00"` | Lecturas entre dos fechas (hora de Panamá) |

Las mismas consultas están en `sql/consultas.sql` para correrlas en DB Browser for SQLite.

![Consulta de eventos](docs/img/consultas.png)

## 6. Lógica de control

**Modo AUTO** (por defecto):
- Humedad del suelo < 30 % → enciende riego; > 60 % → lo apaga (histéresis para que no parpadee).
- Luz < 30 % → enciende la luz de cultivo.
- Temperatura > 35 °C → suena la alarma.

**Modo MANUAL:** solo obedece comandos de la nube. Cualquier comando a un actuador pasa el sistema a
MANUAL automáticamente; el toggle *Modo* del dashboard o el botón físico lo devuelven a AUTO.

## 7. Buenas prácticas aplicadas (guía del curso)

| Regla | Dónde |
|---|---|
| #1 Wi-Fi con timeout | `red.conectar_wifi()` |
| #2 NTP con try/except | `red.sincronizar_hora()` |
| #3 Telemetría JSON con timestamp | `main.leer_y_publicar()` |
| #4 Decodificar bytes y validar JSON | `control.procesar_mensaje()` |
| #5 Tópicos jerárquicos y CLIENT_ID único | `config.py`, `mqtt_cliente.py` (`machine.unique_id()`) |
| #6 callback → connect → subscribe antes del bucle | `ClienteMQTT.conectar()` |
| #7 Timer en vez de `sleep` largos | `main.py` (`Timer` + bandera) |
| #8 IRQ con debounce | `main.al_presionar_boton()` |
| #11 Token en comandos | `control.procesar_mensaje()` |
| #12 Log de auditoría | `control._registrar_auditoria()` → `auditoria.log` |
| #13 Store & Forward | `mqtt_cliente.publicar()` → `pendientes.txt` |

> Se usa la memoria flash interna del ESP32 en lugar de una MicroSD para simplificar el circuito.
> Las reglas #9 y #10 (servidor web embebido) no se pidieron en el parcial; el dashboard lo cubre Adafruit IO.
