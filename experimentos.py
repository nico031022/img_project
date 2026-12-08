"""Ejecuta y registra la comparación de métodos sobre los mosaicos de desarrollo."""

import argparse
import csv
import json
import platform
from collections import defaultdict
from itertools import product
from pathlib import Path
from statistics import mean

import numpy as np
import skimage

import figuras
from mosaico import compatibilidad, ensamblador, evaluacion, interleave, randomizador, utils


GRILLAS = ((4, 4), (6, 6), (9, 9), (5, 8))
SEMILLAS = (7, 17, 42)
VARIANTES = tuple(product(("mse", "lab"), (False, True)))
AGRUPACIONES = ("d", "grilla", "imagen", "semilla")


def medir_caso(caso, nombre_imagen):
    filas, columnas = caso["filas"], caso["columnas"]
    d, semilla = caso["interleave"], caso["semilla"]
    ancla = utils.ancla_a_externo(caso["ancla"])
    gt = caso["matriz_gt"]
    registros = []
    ranking = {}
    for costo, intercambios in VARIANTES:
        resultado = ensamblador.reconstruir(caso["mosaico"], filas, columnas, ancla,
                                            costo=costo, intercambios=intercambios)
        d_estimado = resultado["interleave_estimado"]
        diagnosticos = resultado["diagnosticos"]
        metricas = evaluacion.evaluar_caso(resultado["matriz_estimada"], gt, d_estimado, d)
        if costo not in ranking:
            parches = interleave.extraer_parches(caso["mosaico"], filas, columnas, d_estimado)
            if costo == "mse":
                matrices = compatibilidad.calcular_matrices_costo(parches, compatibilidad.costo_baseline)
            else:
                matrices = compatibilidad.calcular_matrices_lab(parches, d_estimado)
            ranking[costo] = evaluacion.diagnostico_compatibilidad(*matrices, gt)["porcentaje_primer_lugar"]

        registros.append({
            "caso": randomizador.nombre_caso(nombre_imagen, filas, columnas, d, semilla),
            "imagen": nombre_imagen,
            "grilla": f"{filas}x{columnas}",
            "filas": filas,
            "columnas": columnas,
            "alto_parche": caso["alto_parche"],
            "ancho_parche": caso["ancho_parche"],
            "d": d,
            "semilla": semilla,
            "costo": costo,
            "intercambios": intercambios,
            "d_estimado": d_estimado,
            **metricas,
            "vecino_primero_pct": ranking[costo],
            "intercambios_aceptados": diagnosticos["intercambios_aceptados"],
            "costo_inicial": diagnosticos["costo_inicial"],
            "costo_final": diagnosticos["costo_final"],
            **{f"segundos_{etapa}": tiempo for etapa, tiempo in diagnosticos["tiempos_segundos"].items()},
        })
    return registros


def resumir(registros):
    grupos = defaultdict(list)
    for registro in registros:
        metodo = (registro["costo"], registro["intercambios"])
        grupos["global", "todos", *metodo].append(registro)
        for columna in AGRUPACIONES:
            grupos[columna, registro[columna], *metodo].append(registro)

    resumen = []
    for (dimension, valor, costo, intercambios), grupo in grupos.items():
        tiempos = [fila["segundos_total"] for fila in grupo]
        resumen.append({
            "dimension": dimension,
            "valor": valor,
            "costo": costo,
            "intercambios": intercambios,
            **evaluacion.resumir(grupo),
            "interleave_correctos": sum(fila["interleave_correcto"] for fila in grupo),
            "permutaciones_validas": sum(fila["es_permutacion"] for fila in grupo),
            "vecino_primero_pct": mean(fila["vecino_primero_pct"] for fila in grupo),
            "segundos_p50": float(np.median(tiempos)),
            "segundos_p95": float(np.percentile(tiempos, 95)),
            "segundos_max": max(tiempos),
        })
    return resumen


def escribir_csv(ruta, registros, campos):
    with ruta.open("w", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, campos)
        escritor.writeheader()
        escritor.writerows(registros)


def main():
    parser = argparse.ArgumentParser(description="Reproduce la comparación de MSE, Lab e intercambios")
    parser.add_argument("--originales", type=Path, default=Path("data/originales"), help="carpeta de imágenes RGB JPG o PNG")
    parser.add_argument("--salida", type=Path, default=Path("resultados/experimentos"), help="carpeta de CSV y figuras")
    args = parser.parse_args()
    extensiones = {".jpg", ".jpeg", ".png"}
    rutas = sorted(ruta for ruta in args.originales.glob("*") if ruta.is_file() and ruta.suffix.lower() in extensiones)
    if not rutas:
        parser.error(f"No hay imágenes JPG o PNG en {args.originales}")

    registros = []
    omitidos = []
    for ruta in rutas:
        imagen = utils.leer_imagen(ruta)
        cantidad_anterior = len(registros)
        for (filas, columnas), d, semilla in product(GRILLAS, randomizador.INTERLEAVES_VALIDOS, SEMILLAS):
            try:
                randomizador.validar_configuracion(*imagen.shape[:2], filas, columnas, d)
            except ValueError as error:
                omitidos.append({"imagen": ruta.name, "filas": filas, "columnas": columnas,
                                 "d": d, "semilla": semilla, "motivo": str(error)})
                continue
            caso = randomizador.generar_caso(imagen, filas, columnas, d, semilla)
            registros.extend(medir_caso(caso, ruta.name))
        cantidad = (len(registros) - cantidad_anterior) // len(VARIANTES)
        print(f"{ruta.name}: {cantidad} casos", flush=True)

    if not registros:
        parser.exit(1, "Ninguna imagen admite las configuraciones del experimento\n")

    resumen = resumir(registros)
    args.salida.mkdir(parents=True, exist_ok=True)
    escribir_csv(args.salida / "casos.csv", registros, list(registros[0]))
    escribir_csv(args.salida / "resumen.csv", resumen, list(resumen[0]))
    escribir_csv(args.salida / "omitidos.csv", omitidos, ["imagen", "filas", "columnas", "d", "semilla", "motivo"])
    configuracion = {
        "imagenes": [ruta.name for ruta in rutas],
        "grillas": GRILLAS,
        "interleaves": randomizador.INTERLEAVES_VALIDOS,
        "semillas": SEMILLAS,
        "casos": len(registros) // len(VARIANTES),
        "omitidos": len(omitidos),
        "python": platform.python_version(),
        "sistema": platform.platform(),
        "numpy": np.__version__,
        "scikit_image": skimage.__version__,
    }
    figuras.guardar_resumen(resumen, VARIANTES, args.salida)
    configuracion["ejemplos"] = figuras.guardar_ejemplos(registros, args.originales, args.salida)
    (args.salida / "configuracion.json").write_text(json.dumps(configuracion, indent=2), encoding="utf-8")
    for fila in resumen:
        if fila["dimension"] == "global":
            print(f"{fila['costo']:3}  intercambios={int(fila['intercambios'])}  "
                  f"exactas={fila['casos_completos']}/{fila['numero_casos']}  "
                  f"A_pos={fila['a_pos_promedio']:.3f}  A_adj={fila['a_adj_promedio']:.3f}")
    print(f"Resultados en {args.salida}")


if __name__ == "__main__":
    main()
