"""
consultas.py - Consulta de historicos desde la terminal.

Uso:
    python consultas.py lecturas            # ultimas 20 lecturas
    python consultas.py lecturas -n 50      # ultimas 50
    python consultas.py promedios           # promedio por hora (24 h)
    python consultas.py promedios --horas 6
    python consultas.py rango "2026-11-10 08:00" "2026-11-10 12:00"   # hora de Panama
    python consultas.py eventos
    python consultas.py comandos
"""
import argparse
from datetime import datetime, timedelta, timezone

import database

PANAMA = timezone(timedelta(hours=-5))


def imprimir_tabla(filas):
    if not filas:
        print("(sin registros)")
        return
    columnas = filas[0].keys()
    print(" | ".join(columnas))
    print("-" * 80)
    for fila in filas:
        print(" | ".join(str(fila[c]) for c in columnas))


def a_timestamp(texto):
    """'2026-11-10 08:00' (hora de Panama) -> timestamp Unix."""
    fecha = datetime.strptime(texto, "%Y-%m-%d %H:%M").replace(tzinfo=PANAMA)
    return int(fecha.timestamp())


def main():
    parser = argparse.ArgumentParser(description="Historicos del invernadero")
    parser.add_argument("tipo", choices=["lecturas", "promedios", "rango", "eventos", "comandos"])
    parser.add_argument("extra", nargs="*", help="para 'rango': desde y hasta")
    parser.add_argument("-n", type=int, default=20, help="cantidad de registros")
    parser.add_argument("--horas", type=int, default=24, help="ventana para promedios")
    args = parser.parse_args()

    database.inicializar()

    if args.tipo == "lecturas":
        imprimir_tabla(database.ultimas_lecturas(args.n))
    elif args.tipo == "promedios":
        imprimir_tabla(database.promedios_por_hora(args.horas))
    elif args.tipo == "rango":
        if len(args.extra) != 2:
            parser.error('rango necesita "desde" y "hasta" con formato "AAAA-MM-DD HH:MM"')
        imprimir_tabla(database.lecturas_entre(a_timestamp(args.extra[0]),
                                               a_timestamp(args.extra[1])))
    elif args.tipo == "eventos":
        imprimir_tabla(database.ultimos_eventos(args.n))
    elif args.tipo == "comandos":
        imprimir_tabla(database.ultimos_comandos(args.n))


if __name__ == "__main__":
    main()
