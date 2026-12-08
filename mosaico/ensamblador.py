"""Reconstrucción automática a partir de un mosaico y un ancla conocida."""

from itertools import combinations
from operator import index
from pathlib import Path
from time import perf_counter

import numpy as np

from mosaico import compatibilidad, interleave, randomizador, utils


COSTOS_VALIDOS = ("lab", "mse")


def resolver_orden(horizontal, vertical, filas, columnas, ancla):
    """Llena la frontera desde el ancla interna según el margen entre candidatos."""
    origen, destino = ancla
    orden = np.full((filas, columnas), -1, dtype=int)
    pieza_ancla = utils.posicion_a_numero(*origen, columnas)
    orden[destino] = pieza_ancla
    libres = np.delete(np.arange(filas * columnas), pieza_ancla)

    while libres.size:
        mejor_margen = -np.inf
        for fila, columna in np.argwhere(orden == -1):
            costos_vecinos = []
            if columna > 0 and (izquierda := orden[fila, columna - 1]) >= 0:
                costos_vecinos.append(horizontal[izquierda, libres])
            if columna + 1 < columnas and (derecha := orden[fila, columna + 1]) >= 0:
                costos_vecinos.append(horizontal[libres, derecha])
            if fila > 0 and (arriba := orden[fila - 1, columna]) >= 0:
                costos_vecinos.append(vertical[arriba, libres])
            if fila + 1 < filas and (abajo := orden[fila + 1, columna]) >= 0:
                costos_vecinos.append(vertical[libres, abajo])
            if not costos_vecinos:
                continue

            costos = np.mean(costos_vecinos, axis=0)
            candidato = int(np.argmin(costos))
            segundo = np.partition(costos, 1)[1] if libres.size > 1 else np.inf
            margen = segundo - costos[candidato]
            if margen > mejor_margen:
                mejor_margen = margen
                mejor_celda = fila, columna
                mejor_candidato = candidato

        orden[mejor_celda] = libres[mejor_candidato]
        libres = np.delete(libres, mejor_candidato)
    return orden


def costo_total(orden, horizontal, vertical):
    costo_h = horizontal[orden[:, :-1], orden[:, 1:]].sum()
    costo_v = vertical[orden[:-1, :], orden[1:, :]].sum()
    return float(costo_h + costo_v)


def refinar_orden(orden, horizontal, vertical, destino_ancla):
    """Prueba cada par de celdas una vez y conserva los intercambios que bajan el costo."""
    filas, columnas = orden.shape
    piezas = orden.flatten().tolist()
    uniones = [set() for _ in piezas]
    for celda in range(len(piezas)):
        fila, columna = utils.numero_a_posicion(celda, columnas)
        if columna + 1 < columnas:
            vecina = celda + 1
            union = (0, celda, vecina)
            uniones[celda].add(union)
            uniones[vecina].add(union)
        if fila + 1 < filas:
            vecina = celda + columnas
            union = (1, celda, vecina)
            uniones[celda].add(union)
            uniones[vecina].add(union)

    matrices = (horizontal.tolist(), vertical.tolist())
    ancla = utils.posicion_a_numero(*destino_ancla, columnas)
    movibles = [celda for celda in range(len(piezas)) if celda != ancla]
    aceptados = 0
    for a, b in combinations(movibles, 2):
        afectadas = uniones[a] | uniones[b]
        antes = sum(matrices[direccion][piezas[i]][piezas[j]] for direccion, i, j in afectadas)
        piezas[a], piezas[b] = piezas[b], piezas[a]
        despues = sum(matrices[direccion][piezas[i]][piezas[j]] for direccion, i, j in afectadas)
        if despues < antes:
            aceptados += 1
        else:
            piezas[a], piezas[b] = piezas[b], piezas[a]

    return np.array(piezas, dtype=orden.dtype).reshape(orden.shape), aceptados


def validar_ancla(filas, columnas, ancla):
    """Valida la grilla y devuelve la correspondencia con coordenadas desde 1."""
    try:
        filas, columnas = index(filas), index(columnas)
    except TypeError as error:
        raise ValueError("Las filas y columnas deben ser números enteros") from error
    minimo, maximo = randomizador.MIN_FILAS_COLUMNAS, randomizador.MAX_FILAS_COLUMNAS
    if not (minimo <= filas <= maximo and minimo <= columnas <= maximo):
        raise ValueError(f"Las filas y columnas deben estar entre {minimo} y {maximo}")
    try:
        origen, destino = ancla
        rs, cs = map(index, origen)
        rt, ct = map(index, destino)
    except (TypeError, ValueError) as error:
        raise ValueError("El ancla debe contener dos pares de coordenadas enteras") from error
    if not (1 <= rs <= filas and 1 <= rt <= filas and 1 <= cs <= columnas and 1 <= ct <= columnas):
        raise ValueError("Las coordenadas del ancla deben estar dentro de la grilla")
    return (rs, cs), (rt, ct)


def reconstruir(mosaico, filas, columnas, ancla, *, costo="lab", intercambios=True):
    """Recibe un mosaico RGB uint8 y un ancla ((rs, cs), (rt, ct)) desde 1."""
    inicio = perf_counter()
    if costo not in COSTOS_VALIDOS:
        raise ValueError("El costo debe ser 'lab' o 'mse'")
    if mosaico.ndim != 3 or mosaico.shape[2] != 3 or mosaico.dtype != np.uint8:
        raise ValueError("El mosaico debe ser una imagen RGB de 8 bits")
    ancla = validar_ancla(filas, columnas, ancla)
    ancla_interna = utils.ancla_a_interno(ancla)

    alto_celda, ancho_celda = interleave.calcular_tamano_celda(mosaico, filas, columnas)
    if min(alto_celda, ancho_celda) < randomizador.MIN_TAMANO_PARCHE:
        raise ValueError("Las celdas son demasiado pequeñas para contener parches válidos")
    candidatos = randomizador.interleaves_para_celda(alto_celda, ancho_celda)
    d, porcentajes = interleave.estimar_interleave(mosaico, filas, columnas, candidatos=candidatos)
    parches = interleave.extraer_parches(mosaico, filas, columnas, d)
    fin_extraccion = perf_counter()

    if costo == "lab":
        horizontal, vertical = compatibilidad.calcular_matrices_lab(parches, d)
    else:
        horizontal, vertical = compatibilidad.calcular_matrices_costo(parches, compatibilidad.costo_baseline)
    fin_costos = perf_counter()
    orden = resolver_orden(horizontal, vertical, filas, columnas, ancla_interna)
    fin_crecimiento = perf_counter()
    costo_inicial = costo_total(orden, horizontal, vertical)
    aceptados = 0
    if intercambios:
        orden, aceptados = refinar_orden(orden, horizontal, vertical, ancla_interna[1])
    costo_final = costo_total(orden, horizontal, vertical)
    fin_refinamiento = perf_counter()
    imagen = randomizador.armar_mosaico(parches, orden.ravel(), filas, columnas, d)
    fin = perf_counter()

    return {
        "imagen": imagen,
        "matriz_estimada": orden,
        "interleave_estimado": d,
        "diagnosticos": {
            "metodo": f"{costo}_bordes_crecimiento_por_margen" + ("_con_intercambios" if intercambios else ""),
            "ancla": ancla,
            "porcentaje_ceros": porcentajes,
            "costo_inicial": costo_inicial,
            "costo_final": costo_final,
            "intercambios_aceptados": aceptados,
            "tiempos_segundos": {
                "extraccion": fin_extraccion - inicio,
                "costos": fin_costos - fin_extraccion,
                "ensamblaje": fin - fin_costos,
                "crecimiento": fin_crecimiento - fin_costos,
                "refinamiento": fin_refinamiento - fin_crecimiento,
                "total": fin - inicio,
            },
        },
    }


def guardar_reconstruccion(base, resultado):
    base = Path(base)
    ruta_imagen = base.with_name(base.name + ".png")
    ruta_json = base.with_name(base.name + ".json")
    utils.guardar_imagen(ruta_imagen, resultado["imagen"])
    utils.guardar_resultado(ruta_json, resultado["matriz_estimada"], resultado["interleave_estimado"],
                            diagnosticos=resultado["diagnosticos"])
    return ruta_imagen, ruta_json
