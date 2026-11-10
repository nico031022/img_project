# script para generar un caso de prueba con el randomizador
# se corre desde la carpeta principal de repo, por ejemplo:
#   python randomizar.py data/originales/mountain_flowers.jpg --filas 5 --columnas 6 --interleave 3 --semilla 42
#
# guarda el mosaico y la info del caso en data/casos/ y el ground truth en data/gt/

import argparse
import os
import sys

from mosaico import randomizador
from mosaico import utils


def main():
    parser = argparse.ArgumentParser(description="genera un mosaico desordenado con su ground truth")
    parser.add_argument("imagen", help="ruta de la imagen original")
    parser.add_argument("--filas", type=int, required=True, help="numero de filas R (4 a 9)")
    parser.add_argument("--columnas", type=int, required=True, help="numero de columnas C (4 a 9)")
    parser.add_argument("--interleave", type=int, required=True, help="ancho d de las franjas (0, 1, 3 o 5)")
    parser.add_argument("--semilla", type=int, required=True, help="semilla para desordenar")
    parser.add_argument("--nombre", default=None, help="nombre del caso (opcional)")
    argumentos = parser.parse_args()

    # Except de si la imagen o la configuracion no sirven, salir sin guardar nada
    try:
        imagen = utils.leer_imagen(argumentos.imagen)
        caso = randomizador.generar_caso(imagen, argumentos.filas, argumentos.columnas,
                                         argumentos.interleave, argumentos.semilla)
    except ValueError as error:
        print("Caso rechazado: " + str(error))
        sys.exit(1)

    # nombre defecto: imagen_RxC_dD_sSEMILLA
    nombre_imagen = os.path.basename(argumentos.imagen)
    if argumentos.nombre is None:
        nombre_sin_extension = os.path.splitext(nombre_imagen)[0]
        nombre = (nombre_sin_extension + "_" + str(argumentos.filas) + "x" + str(argumentos.columnas)
                  + "_d" + str(argumentos.interleave) + "_s" + str(argumentos.semilla))
    else:
        nombre = argumentos.nombre

    rutas = randomizador.guardar_caso(nombre, caso, nombre_imagen)

    ancla_externa = utils.ancla_a_externo(caso["ancla"])
    print("Caso generado: " + nombre)
    print("  tamano del mosaico: " + str(caso["mosaico"].shape[0]) + " x " + str(caso["mosaico"].shape[1]))
    print("  tamano de cada parche: " + str(caso["alto_parche"]) + " x " + str(caso["ancho_parche"]))
    print("  ancla: " + str(ancla_externa[0]) + " -> " + str(ancla_externa[1]))
    print("Archivos:")
    for ruta in rutas:
        print("  " + ruta)


if __name__ == "__main__":
    main()
