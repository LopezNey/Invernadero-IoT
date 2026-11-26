-- =====================================================================
-- consultas.sql - Consultas de historicos (se pueden correr en
-- DB Browser for SQLite o con: sqlite3 invernadero.db < consultas.sql)
-- Las mismas consultas estan implementadas en gateway/database.py
-- =====================================================================

-- 1. Ultimas 20 lecturas con fecha legible (hora de Panama, UTC-5)
SELECT id,
       datetime(ts_dispositivo, 'unixepoch', '-5 hours') AS fecha,
       temperatura, humedad, luz, humedad_suelo,
       bomba, luz_cultivo, alarma, modo
FROM lecturas
ORDER BY ts_dispositivo DESC
LIMIT 20;

-- 2. Lecturas de las ultimas 24 horas
SELECT datetime(ts_dispositivo, 'unixepoch', '-5 hours') AS fecha,
       temperatura, humedad, luz, humedad_suelo
FROM lecturas
WHERE ts_dispositivo >= strftime('%s', 'now') - 24 * 3600
ORDER BY ts_dispositivo;

-- 3. Promedio, minimo y maximo por hora (ultimas 24 h)
SELECT strftime('%Y-%m-%d %H:00', ts_dispositivo, 'unixepoch', '-5 hours') AS hora,
       ROUND(AVG(temperatura), 1)   AS temp_prom,
       MIN(temperatura)             AS temp_min,
       MAX(temperatura)             AS temp_max,
       ROUND(AVG(humedad_suelo), 1) AS suelo_prom,
       COUNT(*)                     AS muestras
FROM lecturas
WHERE ts_dispositivo >= strftime('%s', 'now') - 24 * 3600
GROUP BY hora
ORDER BY hora;

-- 4. Ultimos eventos del dispositivo
SELECT datetime(ts_dispositivo, 'unixepoch', '-5 hours') AS fecha, tipo, detalle
FROM eventos
ORDER BY ts_dispositivo DESC
LIMIT 20;

-- 5. Cuantas veces ocurrio cada tipo de evento
SELECT tipo, COUNT(*) AS total
FROM eventos
GROUP BY tipo
ORDER BY total DESC;

-- 6. Historial de comandos enviados desde la nube
SELECT datetime(ts_registro, 'unixepoch', '-5 hours') AS fecha, origen, feed, comando, valor
FROM comandos
ORDER BY ts_registro DESC
LIMIT 20;

-- 7. Intentos de acceso denegado (seguridad)
SELECT datetime(ts_dispositivo, 'unixepoch', '-5 hours') AS fecha, detalle
FROM eventos
WHERE tipo = 'ACCESO_DENEGADO'
ORDER BY ts_dispositivo DESC;
