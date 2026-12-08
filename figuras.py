"""Figuras estáticas generadas por el script de experimentos."""

from math import prod

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

from mosaico import ensamblador, randomizador, utils, visualizacion


ESTILOS = {
    ("mse", False): ("MSE · sin intercambios", "#8795AA", "--"),
    ("mse", True): ("MSE · con intercambios", "#45546C", "-"),
    ("lab", False): ("Lab · sin intercambios", "#3882AC", "--"),
    ("lab", True): ("Lab · con intercambios", "#007C70", "-"),
}


def _guardar(figura, ruta):
    figura.savefig(ruta, dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(figura)


def _eje_porcentajes(eje):
    eje.set_ylim(0, 1.08)
    eje.set_yticks(np.linspace(0, 1, 6))
    eje.yaxis.set_major_formatter(PercentFormatter(1))
    eje.grid(axis="y", color="#E3E8EE")
    eje.set_axisbelow(True)


def guardar_resumen(resumen, variantes, salida):
    indice = {(fila["dimension"], fila["valor"], fila["costo"], fila["intercambios"]): fila for fila in resumen}
    globales = [indice["global", "todos", *metodo] for metodo in variantes]
    figura, eje = plt.subplots(figsize=(10, 4.9), layout="constrained")
    figura.suptitle(f"Exactitud global · {globales[0]['numero_casos']} mosaicos", fontweight="bold")
    x = np.arange(3)
    ancho = 0.18
    for i, (metodo, fila) in enumerate(zip(variantes, globales)):
        etiqueta, color, _ = ESTILOS[metodo]
        valores = [fila["a_pos_promedio"], fila["a_adj_promedio"], fila["tasa_exito"]]
        barras = eje.bar(x + (i - 1.5) * ancho, valores, ancho, label=etiqueta, color=color)
        eje.bar_label(barras, labels=[f"{valor:.1%}" for valor in valores], fontsize=8, padding=3)
    eje.set_xticks(x, ["Exactitud de posición", "Exactitud de adyacencias", "Reconstrucciones exactas"])
    _eje_porcentajes(eje)
    eje.legend(loc="upper center", bbox_to_anchor=(0.5, -0.12), ncols=2, frameon=False)
    _guardar(figura, salida / "comparacion.png")

    separaciones = sorted({fila["valor"] for fila in resumen if fila["dimension"] == "d"})
    grillas = sorted({fila["valor"] for fila in resumen if fila["dimension"] == "grilla"},
                     key=lambda grilla: (prod(map(int, grilla.split("x"))), grilla))
    figura, ejes = plt.subplots(1, 3, figsize=(13.2, 4.4), layout="constrained")
    figura.suptitle("Sensibilidad al interleave y a la grilla", fontweight="bold")
    for eje, dimension, valores, titulo in (
        (ejes[0], "d", separaciones, "Reconstrucciones exactas por interleave"),
        (ejes[1], "grilla", grillas, "Reconstrucciones exactas por grilla"),
    ):
        for metodo in variantes:
            etiqueta, color, estilo = ESTILOS[metodo]
            tasas = [indice[dimension, valor, *metodo]["tasa_exito"] for valor in valores]
            eje.plot(valores, tasas, color=color, ls=estilo, marker="o", label=etiqueta)
        eje.set_title(titulo, fontsize=10)
        _eje_porcentajes(eje)
    ejes[0].set_xlabel("Interleave d (px)")
    ejes[0].set_xticks(separaciones)
    ejes[1].set_xlabel("Filas × columnas")
    ejes[1].set_xticks(grillas, [grilla.replace("x", " × ") for grilla in grillas])
    for costo in ("mse", "lab"):
        tasas = [indice["d", d, costo, True]["vecino_primero_pct"] / 100 for d in separaciones]
        ejes[2].plot(separaciones, tasas, marker="o", color=ESTILOS[costo, True][1],
                     label="MSE" if costo == "mse" else "Lab")
    ejes[2].set_title("Vecino verdadero en primer lugar", fontsize=10)
    ejes[2].set_xlabel("Interleave d (px)")
    ejes[2].set_xticks(separaciones)
    _eje_porcentajes(ejes[2])
    ejes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8, ncols=2, frameon=False)
    ejes[2].legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), fontsize=8, ncols=2, frameon=False)
    _guardar(figura, salida / "sensibilidad.png")

    figura, eje = plt.subplots(figsize=(7.3, 4.2), layout="constrained")
    figura.suptitle("Tiempo de reconstrucción por grilla · Lab con intercambios", fontweight="bold")
    tiempos = [indice["grilla", grilla, "lab", True] for grilla in grillas]
    eje.plot(grillas, [fila["segundos_p50"] for fila in tiempos], marker="o", color="#007C70", label="Mediana")
    eje.plot(grillas, [fila["segundos_p95"] for fila in tiempos], marker="s", color="#45546C", label="Percentil 95")
    eje.set_xticks(grillas, [grilla.replace("x", " × ") for grilla in grillas])
    eje.set_xlabel("Filas × columnas")
    eje.set_ylabel("Segundos por caso")
    eje.set_ylim(bottom=0)
    eje.grid(axis="y", color="#E3E8EE")
    eje.legend(frameon=False)
    _guardar(figura, salida / "tiempos.png")


def guardar_ejemplos(registros, originales, salida):
    principal = [fila for fila in registros if fila["costo"] == "lab" and fila["intercambios"]]
    ejemplos = []
    exactos = [fila for fila in principal if fila["completo"]]
    fallos = [fila for fila in principal if not fila["completo"]]
    if exactos:
        exacto = max(exactos, key=lambda fila: (fila["d"], fila["filas"] * fila["columnas"]))
        ejemplos.append(("Reconstrucción exacta", exacto))
    if fallos:
        fallo = min(fallos, key=lambda fila: (fila["a_pos"], -fila["d"]))
        ejemplos.append(("Caso de falla", fallo))

    figura = plt.figure(figsize=(11, 3.6 * len(ejemplos)), layout="constrained")
    subfiguras = figura.subfigures(len(ejemplos), 1, squeeze=False).ravel()
    figura.suptitle("Reconstrucciones con Lab e intercambios", fontweight="bold")
    for subfigura, (etiqueta, fila) in zip(subfiguras, ejemplos):
        original = utils.leer_imagen(originales / fila["imagen"])
        rejilla = fila["filas"], fila["columnas"]
        caso = randomizador.generar_caso(original, *rejilla, fila["d"], fila["semilla"])
        resultado = ensamblador.reconstruir(caso["mosaico"], *rejilla, utils.ancla_a_externo(caso["ancla"]))
        interpolada = visualizacion.interpolar_franjas(resultado["imagen"], *rejilla, resultado["interleave_estimado"])
        subtitulo = f"{etiqueta} · {fila['caso']} · A_pos {fila['a_pos']:.1%} · A_adj {fila['a_adj']:.1%}"
        subfigura.suptitle(subtitulo, fontsize=10)
        for eje, titulo, imagen in zip(
            subfigura.subplots(1, 4),
            ("Original recortada", "Mosaico desordenado", "Reconstrucción con franjas", "Vista interpolada"),
            (caso["imagen_recortada"], caso["mosaico"], resultado["imagen"], interpolada),
        ):
            eje.imshow(imagen)
            eje.set_title(titulo, fontsize=9)
            eje.set_axis_off()
    _guardar(figura, salida / "ejemplos.png")
    return {etiqueta: fila["caso"] for etiqueta, fila in ejemplos}
