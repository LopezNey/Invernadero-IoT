# Documentación de la Arquitectura IoT

## 1. Capas

| Capa | Componentes | Responsabilidad |
|---|---|---|
| **Percepción** | ESP32 (Wokwi), DHT22, LDR, potenciómetro, botón, relé, LED, buzzer | Medir el ambiente y actuar sobre él. Toma decisiones locales en modo AUTO. |
| **Red** | Wi-Fi `Wokwi-GUEST`, broker MQTT público EMQX (`broker.emqx.io:1883`) | Transportar mensajes con el patrón publicar/suscribir. |
| **Procesamiento** | Gateway Python (`paho-mqtt`) + SQLite | Persistir lecturas, eventos y comandos; traducir entre el broker y la nube. |
| **Aplicación / Nube** | Adafruit IO (feeds + dashboard) | Visualización en tiempo real y control remoto. |

![Arquitectura](img/arquitectura.png)

**¿Por qué un gateway?** El ESP32 no puede alojar una base SQLite ni conviene darle las
credenciales de la nube. El gateway centraliza la persistencia, guarda la llave de Adafruit IO
fuera del dispositivo y agrega el token de seguridad a los comandos.

## 2. Tópicos MQTT (broker EMQX)

Base: `utp/fisc/ds8/grupo1gs232/invernadero_01`

| Tópico | Dirección | Contenido |
|---|---|---|
| `.../telemetria` | ESP32 → gateway | Lecturas + estado de actuadores cada 15 s |
| `.../eventos` | ESP32 → gateway | Riego, luz, alarma, cambio de modo, comandos ejecutados, accesos denegados |
| `.../control` | gateway → ESP32 | Comandos con token |

### Formato de mensajes

**Telemetría**
```json
{"device_id": "invernadero_01", "temperatura": 28.0, "humedad": 60.0,
 "luz": 72.5, "humedad_suelo": 45.1, "bomba": 0, "luz_cultivo": 0,
 "alarma": 0, "modo": "AUTO", "timestamp": 1794088780}
```

**Evento**
```json
{"device_id": "invernadero_01", "tipo": "RIEGO_ON", "detalle": "suelo=15.3%", "timestamp": 1794088780}
```

**Comando**
```json
{"auth_token": "UTP_SECURE_2026", "cmd": "SET_BOMBA", "val": 1}
```
Comandos válidos: `SET_BOMBA`, `SET_LUZ`, `SET_ALARMA` (`val` 1/0) y `SET_MODO` (`val` `"AUTO"`/`"MANUAL"`).

## 3. Flujo de datos

![Flujo de datos](img/flujo_datos.png)

1. **Ascendente:** Timer (15 s) → leer sensores → control automático → JSON → `telemetria` → gateway → `INSERT` en `lecturas` → feeds de Adafruit IO → gráfica.
2. **Descendente:** usuario toca un toggle → feed `control-*` → gateway arma el JSON con token y lo registra en `comandos` → `control` → ESP32 valida token → ejecuta → publica evento `COMANDO_EJECUTADO` → tabla `eventos`.
3. **Sin conexión:** si `publish` falla, el JSON se guarda en `pendientes.txt` (flash) y se reenvía al reconectar.

## 4. Configuración de la plataforma Cloud (Adafruit IO)

**Plan gratuito:** 10 feeds y 30 datos por minuto. El sistema usa 9 feeds y ~16 datos/min.

### 4.1 Feeds (menú **Feeds → New Feed**)
El *key* (nombre en minúsculas) debe coincidir exactamente:

| Feed key | Uso |
|---|---|
| `temperatura` | Telemetría |
| `humedad` | Telemetría |
| `luz` | Telemetría |
| `humedad-suelo` | Telemetría |
| `eventos` | Texto de eventos del dispositivo |
| `control-bomba` | Comando (toggle) |
| `control-luz` | Comando (toggle) |
| `control-alarma` | Comando (toggle) |
| `control-modo` | Comando (toggle) |

### 4.2 Dashboard (menú **Dashboards → New Dashboard → "Invernadero"**)

| Bloque | Feed | Configuración |
|---|---|---|
| Line Chart | `temperatura`, `humedad` | Historial 1 hora |
| Gauge | `temperatura` | Mín 0, Máx 50 |
| Gauge | `humedad-suelo` | Mín 0, Máx 100 |
| Line Chart | `luz`, `humedad-suelo` | Historial 1 hora |
| Toggle | `control-bomba` | On: `ON`, Off: `OFF` (valores por defecto) |
| Toggle | `control-luz` | On: `ON`, Off: `OFF` |
| Toggle | `control-alarma` | On: `ON`, Off: `OFF` |
| Toggle | `control-modo` | On text: `AUTO`, Off text: `MANUAL` (cualquiera de los dos funciona) |
| Stream | `eventos` | Muestra el registro de eventos en vivo |

### 4.3 Credenciales
Username y Active Key (ícono 🔑 en io.adafruit.com) se pasan al gateway como variables de entorno
`AIO_USERNAME` y `AIO_KEY`. **No se suben a GitHub.**

### 4.4 Capturas

![Feeds en Adafruit IO](img/feeds_adafruit.png)

![Dashboard en Adafruit IO](img/dashboard_adafruit.png)

## 5. Base de datos

| Tabla | Qué guarda |
|---|---|
| `lecturas` | Cada muestreo: sensores, estado de actuadores, modo, `ts_dispositivo` (NTP) y `ts_registro` (gateway) |
| `eventos` | Todo lo que el dispositivo reporta (riego, alarmas, comandos ejecutados, accesos denegados) |
| `comandos` | Comandos enviados desde la nube (origen, feed, comando, valor) |

Se guardan dos timestamps para poder medir la latencia y para que los datos reenviados por
Store & Forward conserven la hora real en que se midieron.

## 6. Seguridad

- Token `auth_token` obligatorio en cada comando; si no coincide, el ESP32 no actúa, escribe en
  `auditoria.log` y publica `ACCESO_DENEGADO`.
- Credenciales de la nube solo en el gateway, por variables de entorno.
- Limitación conocida: el broker es público y sin TLS (puerto 1883). En producción se usaría el
  puerto 8883 con TLS y usuario/contraseña en el broker.
