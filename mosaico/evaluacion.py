# evaluacion externa: comparar P_hat con el ground truth P_GT
# se usa solo despues de ensamblar, el ensamblador nunca lee el ground truth

# metricas:
#   A_pos = parches en su celda correcta / (R*C)
#   A_adj = adyacencias verdaderas recuperadas / N_adj,   con N_adj = R(C-1) + (R-1)C
# (en el code las matrices parten en 0)
# al final esta el diagnostico de compatibilidad, que tambien usa el ground truth

import json

import numpy as np

from mosaico import utils


def leer_gt(ruta_gt):
    # leer el ground truth que guardo el randomizador
    # devuelve la matriz partiendo en 0 y el interleave real
    with open(ruta_gt) as archivo:
        info_gt = json.load(archivo)

    matriz_gt = utils.matriz_orden_a_interno(info_gt["matriz_gt"])
    interleave_real = info_gt["interleave"]
    return matriz_gt, interleave_real


def revisar_tamanos(matriz_estimada, matriz_gt):
    # las dos matrices tienen que ser de R x C
    if matriz_estimada.shape != matriz_gt.shape:
        raise ValueError("P_hat es de " + str(matriz_estimada.shape)
                         + " pero P_GT es de " + str(matriz_gt.shape))


def calcular_a_pos(matriz_estimada, matriz_gt):
    # contar en cuantas celdas quedo el parche correcto
    matriz_estimada = np.array(matriz_estimada)
    matriz_gt = np.array(matriz_gt)
    revisar_tamanos(matriz_estimada, matriz_gt)

    num_filas = matriz_gt.shape[0]
    num_columnas = matriz_gt.shape[1]

    correctos = 0
    for fila in range(num_filas):
        for columna in range(num_columnas):
            if matriz_estimada[fila, columna] == matriz_gt[fila, columna]:
                correctos = correctos + 1

    a_pos = correctos / (num_filas * num_columnas)
    return a_pos


def sacar_adyacencias(matriz):
    # list con todos los pares de vecinos de la matriz:
    # ("horizontal", a, b) si el parche a esta justo a la izquierda de b
    # ("vertical", a, b)   si el parche a esta justo arriba de b
    # asi cada union se cuenta una sola vez, como dice el enunciado
    num_filas = matriz.shape[0]
    num_columnas = matriz.shape[1]

    adyacencias = []
    for fila in range(num_filas):
        for columna in range(num_columnas):
            parche = int(matriz[fila, columna])

            if columna + 1 < num_columnas:
                vecino_derecha = int(matriz[fila, columna + 1])
                adyacencias.append(("horizontal", parche, vecino_derecha))

            if fila + 1 < num_filas:
                vecino_abajo = int(matriz[fila + 1, columna])
                adyacencias.append(("vertical", parche, vecino_abajo))

    return adyacencias


def calcular_a_adj(matriz_estimada, matriz_gt):
    # para cada par de vecinos del ground truth, revisar si en P_hat tambien son vecinos
    # en la misma direccion. no importa en que posicion quedaron (puede estar todo corrido)
    matriz_estimada = np.array(matriz_estimada)
    matriz_gt = np.array(matriz_gt)
    revisar_tamanos(matriz_estimada, matriz_gt)

    num_filas = matriz_gt.shape[0]
    num_columnas = matriz_gt.shape[1]

    adyacencias_verdaderas = sacar_adyacencias(matriz_gt)
    # set para que buscar sea rapido
    adyacencias_estimadas = set(sacar_adyacencias(matriz_estimada))

    recuperadas = 0
    for adyacencia in adyacencias_verdaderas:
        if adyacencia in adyacencias_estimadas:
            recuperadas = recuperadas + 1

    n_adj = num_filas * (num_columnas - 1) + (num_filas - 1) * num_columnas
    a_adj = recuperadas / n_adj
    return a_adj


def evaluar_caso(matriz_estimada, matriz_gt, interleave_estimado=None, interleave_real=None):
    # todas las metricas de un caso juntas
    matriz_estimada = np.array(matriz_estimada)
    matriz_gt = np.array(matriz_gt)

    a_pos = calcular_a_pos(matriz_estimada, matriz_gt)
    a_adj = calcular_a_adj(matriz_estimada, matriz_gt)

    # revisar si P_hat tiene cada parche una sola vez
    # (si hay repetidos se evalua igual, pero quiere decir que el ensamblador tiene un error)
    numero_parches = matriz_gt.size
    lista_parches = sorted(matriz_estimada.flatten().tolist())
    es_permutacion = lista_parches == list(range(numero_parches))

    resultado = {
        "a_pos": a_pos,
        "a_adj": a_adj,
        "completo": a_pos == 1.0,
        "es_permutacion": es_permutacion,
    }

    # si se entregan los dos interleaves, ver si el d quedo bien
    if interleave_estimado is not None and interleave_real is not None:
        resultado["interleave_correcto"] = interleave_estimado == interleave_real

    return resultado


def resumir(lista_resultados):
    # promedio de A_pos y A_adj, y tasa de exito (casos con A_pos = 1)
    numero_casos = len(lista_resultados)
    if numero_casos == 0:
        raise ValueError("No hay resultados para resumir")

    suma_a_pos = 0
    suma_a_adj = 0
    casos_completos = 0
    for resultado in lista_resultados:
        suma_a_pos = suma_a_pos + resultado["a_pos"]
        suma_a_adj = suma_a_adj + resultado["a_adj"]
        if resultado["completo"]:
            casos_completos = casos_completos + 1

    resumen = {
        "numero_casos": numero_casos,
        "a_pos_promedio": suma_a_pos / numero_casos,
        "a_adj_promedio": suma_a_adj / numero_casos,
        "casos_completos": casos_completos,
        "tasa_exito": casos_completos / numero_casos,
    }
    return resumen


# ---------------
# diagnostico de compatibilidad
# ---------------

def diagnostico_compatibilidad(costo_horizontal, costo_vertical, matriz_gt):
    # que tan bien un costo reconoce a los vecinos verdaderos
    # para cada par de vecinos verdaderos (a, b) se ordenan todos los candidatos a ir
    # a la derecha (o abajo) de a, de menor a mayor costo, y se ve en que lugar quedo b
    # lugar 1 = el costo eligio al vecino correcto
    adyacencias = sacar_adyacencias(np.array(matriz_gt))

    lugares = []
    for direccion, parche_a, parche_b in adyacencias:
        if direccion == "horizontal":
            costos = costo_horizontal[parche_a, :]
        else:
            costos = costo_vertical[parche_a, :]

        # cuantos candidatos tienen costo menor o igual que el vecino verdadero (contandolo a el)
        # si hay empate cuenta en contra, porque el costo no supo distinguir
        costo_verdadero = costos[parche_b]
        lugar = int(np.sum(costos <= costo_verdadero))
        lugares.append(lugar)

    veces_primer_lugar = 0
    for lugar in lugares:
        if lugar == 1:
            veces_primer_lugar = veces_primer_lugar + 1

    diagnostico = {
        "numero_adyacencias": len(lugares),
        "porcentaje_primer_lugar": 100.0 * veces_primer_lugar / len(lugares),
        "lugar_promedio": sum(lugares) / len(lugares),
        "lugares": lugares,
    }
    return diagnostico
