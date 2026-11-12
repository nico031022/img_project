# script de evaluacion externa, para compara los resultados del ensamblador con el ground truth
# se corre asi:
#   python evaluar.py resultados/mountain_flowers_5x6_d3_s42.json     (un caso)
#   python evaluar.py resultados                                       (todos los casos de la carpeta)

# para cada resultados/<nombre>.json busca el ground truth en data/gt/<nombre>.json

import argparse
import os
import sys

from mosaico import evaluacion
from mosaico import utils


def main():
    parser = argparse.ArgumentParser(description="evalua los resultados del ensamblador con el ground truth")
    parser.add_argument("entrada", help="archivo de resultados (.json) o carpeta con varios")
    parser.add_argument("--carpeta_gt", default=os.path.join("data", "gt"),
                        help="carpeta con el ground truth (por defecto data/gt)")
    argumentos = parser.parse_args()

    # armar list de archivos de resultados
    rutas = []
    if os.path.isdir(argumentos.entrada):
        for nombre_archivo in sorted(os.listdir(argumentos.entrada)):
            if nombre_archivo.endswith(".json"):
                rutas.append(os.path.join(argumentos.entrada, nombre_archivo))
    else:
        rutas.append(argumentos.entrada)

    if len(rutas) == 0:
        print("No hay archivos de resultados en " + argumentos.entrada)
        sys.exit(1)

    lista_resultados = []
    print(f"{'caso':42s} {'A_pos':>7s} {'A_adj':>7s} {'d ok':>6s} {'permutacion':>12s}")

    for ruta in rutas:
        nombre = os.path.splitext(os.path.basename(ruta))[0]
        ruta_gt = os.path.join(argumentos.carpeta_gt, nombre + ".json")
        if not os.path.exists(ruta_gt):
            print(nombre + ": no hay ground truth en " + ruta_gt + ", se salta")
            continue

        matriz_estimada, interleave_estimado = utils.leer_resultado(ruta)
        matriz_gt, interleave_real = evaluacion.leer_gt(ruta_gt)

        try:
            resultado = evaluacion.evaluar_caso(matriz_estimada, matriz_gt, interleave_estimado, interleave_real)
        except ValueError as error:
            print(nombre + ": " + str(error))
            continue

        lista_resultados.append(resultado)

        texto_d = "si" if resultado["interleave_correcto"] else "no"
        texto_permutacion = "si" if resultado["es_permutacion"] else "no"
        print(f"{nombre:42s} {resultado['a_pos']:7.3f} {resultado['a_adj']:7.3f} {texto_d:>6s} {texto_permutacion:>12s}")

    if len(lista_resultados) == 0:
        print("No se pudo evaluar ningun caso")
        sys.exit(1)

    resumen = evaluacion.resumir(lista_resultados)
    print()
    print("casos evaluados: " + str(resumen["numero_casos"]))
    print(f"A_pos promedio: {resumen['a_pos_promedio']:.3f}")
    print(f"A_adj promedio: {resumen['a_adj_promedio']:.3f}")
    print(f"tasa de exito (A_pos = 1): {resumen['casos_completos']} de {resumen['numero_casos']}"
          f" ({100 * resumen['tasa_exito']:.1f} %)")


if __name__ == "__main__":
    main()
