# randomizador de parches, a:
# recorte centrado, sacar parches, poner el interleave y armar el mosaico
# aca no hay nada aleatorio, el orden de los parches se entrega desde afuera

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
