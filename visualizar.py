"""Genera una vista interpolada a partir del PNG y JSON del ensamblador."""

import argparse
from pathlib import Path

from mosaico import utils, visualizacion


def main():
    parser = argparse.ArgumentParser(description="Rellena las franjas de una reconstrucción")
    parser.add_argument("imagen", type=Path, help="PNG reconstruido")
    parser.add_argument("--resultado", type=Path, help="JSON del ensamblador, por defecto junto al PNG")
    parser.add_argument("--salida", type=Path, help="ruta del PNG interpolado")
    args = parser.parse_args()
    ruta_json = args.resultado or args.imagen.with_suffix(".json")
    salida = args.salida or args.imagen.with_name(args.imagen.stem + "_interpolada.png")
    try:
        orden, d = utils.leer_resultado(ruta_json)
        filas, columnas = orden.shape
        imagen = visualizacion.interpolar_franjas(utils.leer_imagen(args.imagen), filas, columnas, d)
        utils.guardar_imagen(salida, imagen)
    except (OSError, KeyError, TypeError, ValueError) as error:
        parser.exit(1, f"No se pudo interpolar: {error}\n")
    print(salida)


if __name__ == "__main__":
    main()
