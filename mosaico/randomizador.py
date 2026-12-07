# randomizador de parches
# a: recorte centrado, sacar parches, poner el interleave y armar el mosaico
#    (aca no hay nada aleatorio, el orden de los parches se entrega desde afuera)
# b: desordenar con una semilla, ground truth, ancla y guardar los archivos

import json
import os
from pathlib import Path

import numpy as np

from mosaico import utils


# ---------------------
# limites del enunciado
# ----------------------

INTERLEAVES_VALIDOS = [0, 1, 3, 5]
MIN_FILAS_COLUMNAS = 4
MAX_FILAS_COLUMNAS = 9
MIN_TAMANO_PARCHE = 64
MAX_TAMANO_PARCHE = 512


def interleaves_para_celda(alto_celda, ancho_celda):
    return [d for d in INTERLEAVES_VALIDOS
            if min(alto_celda, ancho_celda) - d >= MIN_TAMANO_PARCHE
            and max(alto_celda, ancho_celda) - d <= MAX_TAMANO_PARCHE]


def validar_configuracion(alto_original, ancho_original, num_filas, num_columnas, interleave):
    # revisar que la configuracion que cumpla
    # calcular el tamano de las celdas y de los parches
    if interleave not in INTERLEAVES_VALIDOS:
        raise ValueError("El interleave tiene que ser 0, 1, 3 o 5, pero es " + str(interleave))

    if num_filas < MIN_FILAS_COLUMNAS or num_filas > MAX_FILAS_COLUMNAS:
        raise ValueError("R tiene que estar entre 4 y 9, pero es " + str(num_filas))

    if num_columnas < MIN_FILAS_COLUMNAS or num_columnas > MAX_FILAS_COLUMNAS:
        raise ValueError("C tiene que estar entre 4 y 9, pero es " + str(num_columnas))

    # tamano de cada celda
    alto_celda = alto_original // num_filas
    ancho_celda = ancho_original // num_columnas

    # tamano util de cada parche
    alto_parche = alto_celda - interleave
    ancho_parche = ancho_celda - interleave

    if alto_parche < MIN_TAMANO_PARCHE or alto_parche > MAX_TAMANO_PARCHE:
        raise ValueError("El alto de los parches queda en " + str(alto_parche)
                         + " px, pero tiene que estar entre 64 y 512")

    if ancho_parche < MIN_TAMANO_PARCHE or ancho_parche > MAX_TAMANO_PARCHE:
        raise ValueError("El ancho de los parches queda en " + str(ancho_parche)
                         + " px, pero tiene que estar entre 64 y 512")

    return alto_celda, ancho_celda, alto_parche, ancho_parche


def calcular_margenes(interleave):
    # ceros antes y despues del parche dentro de cada celda
    # d = 2q + 1 -> q ceros antes y q + 1 despues
    # con d = 0 queda 0 y 0, asi que no hay que separar ese caso
    margen_antes = interleave // 2
    margen_despues = interleave - margen_antes
    return margen_antes, margen_despues


def recorte_centrado(imagen, alto_recorte, ancho_recorte):
    # cortar la imagen al centro para que quede de alto_recorte x ancho_recorte
    alto_original = imagen.shape[0]
    ancho_original = imagen.shape[1]

    fila_inicio = (alto_original - alto_recorte) // 2
    columna_inicio = (ancho_original - ancho_recorte) // 2

    imagen_recortada = imagen[fila_inicio:fila_inicio + alto_recorte,
                              columna_inicio:columna_inicio + ancho_recorte]
    return imagen_recortada


def sacar_parches(imagen_recortada, num_filas, num_columnas, interleave):
    # sacar los R*C parches en el orden original, fila por fila (k = r*C + c)
    # los pixeles que caen en las franjas del interleave se botan
    alto_celda = imagen_recortada.shape[0] // num_filas
    ancho_celda = imagen_recortada.shape[1] // num_columnas
    alto_parche = alto_celda - interleave
    ancho_parche = ancho_celda - interleave

    # margen_despues no se usa aca, esos pixeles son los que se botan
    margen_antes, margen_despues = calcular_margenes(interleave)

    lista_parches = []
    for fila in range(num_filas):
        for columna in range(num_columnas):
            fila_inicio = fila * alto_celda + margen_antes
            columna_inicio = columna * ancho_celda + margen_antes

            parche = imagen_recortada[fila_inicio:fila_inicio + alto_parche,
                                      columna_inicio:columna_inicio + ancho_parche]
            lista_parches.append(parche.copy())

    return lista_parches


def armar_mosaico(lista_parches, orden, num_filas, num_columnas, interleave):
    # armar el mosaico: una imagen de ceros y en cada celda un parche
    # orden[k] = numero (en el orden original) del parche que va en la celda k
    numero_celdas = num_filas * num_columnas
    if len(lista_parches) != numero_celdas or len(orden) != numero_celdas:
        raise ValueError("Tiene que haber R*C = " + str(numero_celdas) + " parches y R*C valores en orden")

    alto_parche = lista_parches[0].shape[0]
    ancho_parche = lista_parches[0].shape[1]
    alto_celda = alto_parche + interleave
    ancho_celda = ancho_parche + interleave
    margen_antes, margen_despues = calcular_margenes(interleave)

    # todo parte en cero, asi las franjas del interleave quedan exactamente en 0
    alto_mosaico = num_filas * alto_celda
    ancho_mosaico = num_columnas * ancho_celda
    mosaico = np.zeros((alto_mosaico, ancho_mosaico, 3), dtype=np.uint8)

    for numero_celda in range(numero_celdas):
        fila, columna = utils.numero_a_posicion(numero_celda, num_columnas)
        parche = lista_parches[orden[numero_celda]]

        fila_inicio = fila * alto_celda + margen_antes
        columna_inicio = columna * ancho_celda + margen_antes

        mosaico[fila_inicio:fila_inicio + alto_parche,
                columna_inicio:columna_inicio + ancho_parche] = parche

    return mosaico


# ---------------------
# parte b
# ---------------------

def calcular_matriz_gt(orden, num_filas, num_columnas):
    # P_GT[r_t, c_t] = numero de la celda de entrada donde quedo el parche de (r_t, c_t)
    # orden[k] dice que parche original quedo en la celda k
    matriz_gt = np.zeros((num_filas, num_columnas), dtype=int)

    numero_celdas = num_filas * num_columnas
    for numero_celda in range(numero_celdas):
        numero_original = int(orden[numero_celda])
        fila_original, columna_original = utils.numero_a_posicion(numero_original, num_columnas)
        matriz_gt[fila_original, columna_original] = numero_celda

    return matriz_gt


def elegir_ancla(orden, num_filas, num_columnas, generador):
    # elegir una celda al azar de la entrada (r_s, c_s)
    # y ver en que posicion de la imagen original va su parche (r_t, c_t)
    numero_celdas = num_filas * num_columnas
    numero_celda = int(generador.integers(0, numero_celdas))
    numero_original = int(orden[numero_celda])

    posicion_entrada = utils.numero_a_posicion(numero_celda, num_columnas)
    posicion_original = utils.numero_a_posicion(numero_original, num_columnas)

    # queda partiendo en 0, se pasa a 1 recien al guardar
    return posicion_entrada, posicion_original


def generar_caso(imagen, num_filas, num_columnas, interleave, semilla):
    # hacer todo el randomizador para una imagen
    # con la misma semilla siempre sale el mismo caso
    alto_original = imagen.shape[0]
    ancho_original = imagen.shape[1]
    alto_celda, ancho_celda, alto_parche, ancho_parche = validar_configuracion(
        alto_original, ancho_original, num_filas, num_columnas, interleave)

    imagen_recortada = recorte_centrado(imagen, num_filas * alto_celda, num_columnas * ancho_celda)
    lista_parches = sacar_parches(imagen_recortada, num_filas, num_columnas, interleave)

    # primero desordenar y despues elegir el ancla, siempre en este orden
    # para que la misma semilla de lo mismo
    generador = np.random.default_rng(semilla)
    orden = generador.permutation(num_filas * num_columnas)

    mosaico = armar_mosaico(lista_parches, orden, num_filas, num_columnas, interleave)
    matriz_gt = calcular_matriz_gt(orden, num_filas, num_columnas)
    ancla = elegir_ancla(orden, num_filas, num_columnas, generador)

    caso = {
        "mosaico": mosaico,
        "imagen_recortada": imagen_recortada,
        "matriz_gt": matriz_gt,
        "ancla": ancla,
        "filas": num_filas,
        "columnas": num_columnas,
        "interleave": interleave,
        "semilla": semilla,
        "alto_celda": alto_celda,
        "ancho_celda": ancho_celda,
        "alto_parche": alto_parche,
        "ancho_parche": ancho_parche,
    }
    return caso


def nombre_caso(nombre_imagen, filas, columnas, interleave, semilla):
    return f"{Path(nombre_imagen).stem}_{filas}x{columnas}_d{interleave}_s{semilla}"


def guardar_caso(nombre, caso, nombre_imagen, carpeta_casos="data/casos", carpeta_gt="data/gt"):
    # lo que puede ver el ensamblador va a carpeta_casos: mosaico, R, C y ancla
    # el ground truth va aparte a carpeta_gt, el ensamblador nunca lo lee
    os.makedirs(carpeta_casos, exist_ok=True)
    os.makedirs(carpeta_gt, exist_ok=True)

    # el mosaico tiene que ir en png, con jpg las franjas dejan de ser exactamente 0
    ruta_mosaico = os.path.join(carpeta_casos, nombre + ".png")
    utils.guardar_imagen(ruta_mosaico, caso["mosaico"])

    # ancla con la convencion del enunciado (parte en 1)
    ancla_externa = utils.ancla_a_externo(caso["ancla"])
    info_caso = {
        "filas": caso["filas"],
        "columnas": caso["columnas"],
        "ancla": [list(ancla_externa[0]), list(ancla_externa[1])],
    }
    ruta_info_caso = os.path.join(carpeta_casos, nombre + ".json")
    with open(ruta_info_caso, "w") as archivo:
        json.dump(info_caso, archivo, indent=2)

    # ground truth, tambien partiendo en 1
    matriz_gt_externa = utils.matriz_orden_a_externo(caso["matriz_gt"])
    info_gt = {
        "imagen_original": nombre_imagen,
        "filas": caso["filas"],
        "columnas": caso["columnas"],
        "interleave": caso["interleave"],
        "semilla": caso["semilla"],
        "alto_celda": caso["alto_celda"],
        "ancho_celda": caso["ancho_celda"],
        "alto_parche": caso["alto_parche"],
        "ancho_parche": caso["ancho_parche"],
        "matriz_gt": matriz_gt_externa.tolist(),
    }
    ruta_info_gt = os.path.join(carpeta_gt, nombre + ".json")
    with open(ruta_info_gt, "w") as archivo:
        json.dump(info_gt, archivo, indent=2)

    # imagen recortada sin desordenar, para comparar despues
    ruta_referencia = os.path.join(carpeta_gt, nombre + "_ref.png")
    utils.guardar_imagen(ruta_referencia, caso["imagen_recortada"])

    rutas = [ruta_mosaico, ruta_info_caso, ruta_info_gt, ruta_referencia]
    return rutas
