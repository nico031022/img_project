# estimar el interleave d y sacar los parches del mosaico
#
# idea: para cada d posible ya sabemos donde tendrian que estar las franjas negras,
# entonces solo hay que revisar si esas filas y columnas son todas 0
# (aca no se usa nada del ground truth, solo el mosaico, R y C)

import numpy as np

from mosaico import randomizador


# se prueban de mayor a menor, el primero que cumple es el d
# si ninguno cumple, el interleave es 0
INTERLEAVES_A_PROBAR = [5, 3, 1]


def calcular_tamano_celda(mosaico, num_filas, num_columnas):
    # el mosaico mide R*alto_celda x C*ancho_celda, asi que tiene que dividir exacto
    alto_mosaico = mosaico.shape[0]
    ancho_mosaico = mosaico.shape[1]

    if alto_mosaico % num_filas != 0:
        raise ValueError("El alto del mosaico (" + str(alto_mosaico) + ") no se puede dividir en "
                         + str(num_filas) + " filas")

    if ancho_mosaico % num_columnas != 0:
        raise ValueError("El ancho del mosaico (" + str(ancho_mosaico) + ") no se puede dividir en "
                         + str(num_columnas) + " columnas")

    alto_celda = alto_mosaico // num_filas
    ancho_celda = ancho_mosaico // num_columnas
    return alto_celda, ancho_celda


def posiciones_franjas(tamano_celda, num_celdas, interleave):
    # filas (o columnas) donde tendria que haber ceros si el interleave fuera este
    # en cada celda van margen_antes ceros al principio y margen_despues al final
    margen_antes, margen_despues = randomizador.calcular_margenes(interleave)

    posiciones = []
    for celda in range(num_celdas):
        inicio_celda = celda * tamano_celda
        fin_celda = inicio_celda + tamano_celda

        # ceros al principio de la celda
        for i in range(margen_antes):
            posiciones.append(inicio_celda + i)

        # ceros al final de la celda
        for i in range(margen_despues):
            posiciones.append(fin_celda - margen_despues + i)

    return posiciones


def porcentaje_ceros(mosaico, filas, columnas):
    # porcentaje de pixeles exactamente en 0 dentro de esas filas y columnas
    # un pixel cuenta como cero solo si R, G y B son 0
    # se revisan solo esas filas y columnas, no la imagen entera (asi es rapido con imagenes grandes)
    if len(filas) == 0 and len(columnas) == 0:
        # con d = 0 no hay franjas, no hay nada que revisar
        return 100.0

    # 1) las filas completas
    pixeles_filas = mosaico[filas, :, :]
    ceros_filas = np.sum(np.all(pixeles_filas == 0, axis=2))
    total_filas = pixeles_filas.shape[0] * pixeles_filas.shape[1]

    # 2) las columnas, pero sin las filas de arriba
    #    (para no contar dos veces los pixeles donde se cruzan)
    filas_revisadas = set(filas)
    otras_filas = []
    for fila in range(mosaico.shape[0]):
        if fila not in filas_revisadas:
            otras_filas.append(fila)

    pixeles_columnas = mosaico[:, columnas, :][otras_filas, :, :]
    ceros_columnas = np.sum(np.all(pixeles_columnas == 0, axis=2))
    total_columnas = pixeles_columnas.shape[0] * pixeles_columnas.shape[1]

    # float() para que quede como numero normal de python y no como np.float64
    porcentaje = float(100.0 * (ceros_filas + ceros_columnas) / (total_filas + total_columnas))
    return porcentaje


def estimar_interleave(mosaico, num_filas, num_columnas, *, candidatos=(0, 1, 3, 5)):
    # probar d = 5, 3 y 1 (en ese orden) y quedarse con el primero
    # que tenga todas sus franjas exactamente en 0
    #
    # las franjas de d = 1 estan dentro de las de d = 3, y las de d = 3 dentro de las de d = 5,
    # asi que el d real siempre cumple. solo nos podriamos equivocar hacia arriba, y para eso
    # la imagen tendria que ser negra justo en esas filas y columnas en todos los parches
    alto_celda, ancho_celda = calcular_tamano_celda(mosaico, num_filas, num_columnas)

    # diagnostico: porcentaje de ceros en las franjas de cada candidato
    diagnostico = {}
    for interleave in INTERLEAVES_A_PROBAR:
        filas = posiciones_franjas(alto_celda, num_filas, interleave)
        columnas = posiciones_franjas(ancho_celda, num_columnas, interleave)
        diagnostico[interleave] = porcentaje_ceros(mosaico, filas, columnas)

    for interleave in INTERLEAVES_A_PROBAR:
        if interleave in candidatos and diagnostico[interleave] == 100.0:
            return interleave, diagnostico

    if 0 in candidatos:
        return 0, diagnostico
    raise ValueError("Ningún interleave coincide con las franjas y el tamaño permitido de los parches")


def extraer_parches(mosaico, num_filas, num_columnas, interleave):
    # con el d ya estimado la geometria es la misma del randomizador,
    # asi que se usa la misma funcion para sacar los parches
    # quedan en el orden de las celdas de entrada (k = r*C + c)
    calcular_tamano_celda(mosaico, num_filas, num_columnas)   # solo para revisar que el tamano calce
    lista_parches = randomizador.sacar_parches(mosaico, num_filas, num_columnas, interleave)
    return lista_parches
