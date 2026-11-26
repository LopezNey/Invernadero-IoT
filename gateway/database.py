"""
database.py - Acceso a la base de datos SQLite.

Funciones para:
  - crear las tablas (ejecuta sql/schema.sql)
  - guardar lecturas, eventos y comandos
  - consultar historicos
Se abre una conexion por operacion: es simple y seguro con los hilos de paho-mqtt.
"""
import sqlite3
import time
from contextlib import contextmanager

import config


@contextmanager
def _conectar():
    """Abre la BD, hace commit si todo salio bien y SIEMPRE la cierra."""
    conexion = sqlite3.connect(config.RUTA_BD)
    conexion.row_factory = sqlite3.Row   # filas accesibles por nombre de columna
    try:
        yield conexion
        conexion.commit()
    finally:
        conexion.close()


def inicializar():
    """Crea las tablas si no existen."""
    with open(config.RUTA_SCHEMA, encoding="utf-8") as f:
        script = f.read()
    with _conectar() as con:
        con.executescript(script)


# ------------------------------------------------------------------ escritura
def guardar_lectura(datos):
    """datos = diccionario de telemetria que envia el ESP32."""
    with _conectar() as con:
        con.execute(
            """INSERT INTO lecturas (dispositivo_id, temperatura, humedad, luz,
                   humedad_suelo, bomba, luz_cultivo, alarma, modo,
                   ts_dispositivo, ts_registro)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (datos["device_id"], datos.get("temperatura"), datos.get("humedad"),
             datos["luz"], datos["humedad_suelo"], datos["bomba"],
             datos["luz_cultivo"], datos["alarma"], datos["modo"],
             datos["timestamp"], int(time.time())),
        )


def guardar_evento(datos):
    with _conectar() as con:
        con.execute(
            """INSERT INTO eventos (dispositivo_id, tipo, detalle, ts_dispositivo, ts_registro)
               VALUES (?, ?, ?, ?, ?)""",
            (datos["device_id"], datos["tipo"], datos.get("detalle"),
             datos["timestamp"], int(time.time())),
        )


def guardar_comando(origen, feed, comando, valor):
    with _conectar() as con:
        con.execute(
            """INSERT INTO comandos (origen, feed, comando, valor, ts_registro)
               VALUES (?, ?, ?, ?, ?)""",
            (origen, feed, comando, str(valor), int(time.time())),
        )


# ------------------------------------------------------------------ consultas
def ultimas_lecturas(limite=20):
    with _conectar() as con:
        return con.execute(
            """SELECT datetime(ts_dispositivo, 'unixepoch', '-5 hours') AS fecha,
                      temperatura, humedad, luz, humedad_suelo,
                      bomba, luz_cultivo, alarma, modo
               FROM lecturas ORDER BY ts_dispositivo DESC LIMIT ?""",
            (limite,),
        ).fetchall()


def lecturas_entre(desde_ts, hasta_ts):
    """Lecturas en un rango de tiempo (timestamps Unix)."""
    with _conectar() as con:
        return con.execute(
            """SELECT datetime(ts_dispositivo, 'unixepoch', '-5 hours') AS fecha,
                      temperatura, humedad, luz, humedad_suelo
               FROM lecturas WHERE ts_dispositivo BETWEEN ? AND ?
               ORDER BY ts_dispositivo""",
            (desde_ts, hasta_ts),
        ).fetchall()


def promedios_por_hora(horas=24):
    desde = int(time.time()) - horas * 3600
    with _conectar() as con:
        return con.execute(
            """SELECT strftime('%Y-%m-%d %H:00', ts_dispositivo, 'unixepoch', '-5 hours') AS hora,
                      ROUND(AVG(temperatura), 1)   AS temp_prom,
                      MIN(temperatura)             AS temp_min,
                      MAX(temperatura)             AS temp_max,
                      ROUND(AVG(humedad_suelo), 1) AS suelo_prom,
                      COUNT(*)                     AS muestras
               FROM lecturas WHERE ts_dispositivo >= ?
               GROUP BY hora ORDER BY hora""",
            (desde,),
        ).fetchall()


def ultimos_eventos(limite=20):
    with _conectar() as con:
        return con.execute(
            """SELECT datetime(ts_dispositivo, 'unixepoch', '-5 hours') AS fecha, tipo, detalle
               FROM eventos ORDER BY ts_dispositivo DESC LIMIT ?""",
            (limite,),
        ).fetchall()


def ultimos_comandos(limite=20):
    with _conectar() as con:
        return con.execute(
            """SELECT datetime(ts_registro, 'unixepoch', '-5 hours') AS fecha,
                      origen, feed, comando, valor
               FROM comandos ORDER BY ts_registro DESC LIMIT ?""",
            (limite,),
        ).fetchall()
