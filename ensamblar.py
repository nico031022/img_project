"""Punto de entrada reproducible para ensamblar un mosaico."""

import argparse
import json
from pathlib import Path

from mosaico import ensamblador, utils


def main():
    parser = argparse.ArgumentParser(description="Reconstruye un mosaico RGB a partir de un ancla")
    parser.add_argument("imagen", type=Path, help="ruta del mosaico desordenado")
    parser.add_argument("--metadatos", type=Path, help="JSON del caso con filas, columnas y ancla")
    parser.add_argument("--filas", type=int)
    parser.add_argument("--columnas", type=int)
    parser.add_argument("--ancla", type=int, nargs=4, metavar=("RS", "CS", "RT", "CT"),
                        help="coordenadas de origen y destino, desde 1")
    parser.add_argument("--costo", choices=ensamblador.COSTOS_VALIDOS, default="lab",
                        help="Lab suavizado por defecto, o MSE para comparar")
    parser.add_argument("--sin-intercambios", action="store_true",
                        help="guardar el orden obtenido al crecer desde el ancla")
    parser.add_argument("--salida", type=Path, help="ruta base sin extensión para el PNG y el JSON")
    argumentos = parser.parse_args()

    manuales = (argumentos.filas, argumentos.columnas, argumentos.ancla)
    try:
        if argumentos.metadatos:
            if any(valor is not None for valor in manuales):
                parser.error("Usa --metadatos o las tres opciones --filas, --columnas y --ancla")
            with argumentos.metadatos.open(encoding="utf-8") as archivo:
                caso = json.load(archivo)
            filas, columnas, ancla = caso["filas"], caso["columnas"], caso["ancla"]
        else:
            if any(valor is None for valor in manuales):
                parser.error("Indica --metadatos o las tres opciones --filas, --columnas y --ancla")
            filas, columnas, (rs, cs, rt, ct) = manuales
            ancla = ((rs, cs), (rt, ct))

        imagen = utils.leer_imagen(argumentos.imagen)
        resultado = ensamblador.reconstruir(imagen, filas, columnas, ancla, costo=argumentos.costo,
                                            intercambios=not argumentos.sin_intercambios)
        base = argumentos.salida or Path("resultados") / argumentos.imagen.stem
        rutas = ensamblador.guardar_reconstruccion(base, resultado)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"No se pudo ensamblar: {error}\n")

    print(f"Interleave estimado: {resultado['interleave_estimado']}")
    for ruta in rutas:
        print(ruta)


if __name__ == "__main__":
    main()
