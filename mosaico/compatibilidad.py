# compatibilidad entre parches
# para cada par (a, b) se calcula un costo: mientras mas chico, mas probable que b vaya pegado a a
#   horizontal: b a la derecha de a
#   vertical:   b abajo de a
# MSE de referencia y descriptor de bordes suavizados en Lab

import numpy as np
from skimage.color import rgb2lab
from skimage.filters import gaussian


def costo_baseline(parche_a, parche_b, direccion):
    # MSE entre el borde de a y el borde de b que quedarian pegados
    # horizontal: ultima columna de a con primera columna de b
    # vertical:   ultima fila de a con primera fila de b
    # pasar a float antes de restar, porque con uint8 10 - 20 da 246
    if direccion == "horizontal":
        borde_a = parche_a[:, -1, :].astype(float)
        borde_b = parche_b[:, 0, :].astype(float)
    elif direccion == "vertical":
        borde_a = parche_a[-1, :, :].astype(float)
        borde_b = parche_b[0, :, :].astype(float)
    else:
        raise ValueError("La direccion tiene que ser 'horizontal' o 'vertical', pero es " + str(direccion))

    # promedio y no suma, para poder comparar bordes de distinto largo (parches rectangulares)
    diferencia = borde_a - borde_b
    costo = float(np.mean(diferencia ** 2))
    return costo


def calcular_matrices_costo(lista_parches, funcion_costo):
    # costo de cada par de parches en las dos direcciones
    #   costo_horizontal[i, j] = costo de poner j a la derecha de i
    #   costo_vertical[i, j]   = costo de poner j abajo de i
    # funcion_costo es la funcion que calcula el costo de un par (por ejemplo costo_baseline),
    # asi despues se puede usar lo mismo con otro costo
    numero_parches = len(lista_parches)

    # un parche no puede ser vecino de si mismo, asi que la diagonal queda en infinito
    costo_horizontal = np.full((numero_parches, numero_parches), np.inf)
    costo_vertical = np.full((numero_parches, numero_parches), np.inf)

    for i in range(numero_parches):
        for j in range(numero_parches):
            if i == j:
                continue
            costo_horizontal[i, j] = funcion_costo(lista_parches[i], lista_parches[j], "horizontal")
            costo_vertical[i, j] = funcion_costo(lista_parches[i], lista_parches[j], "vertical")

    return costo_horizontal, costo_vertical


def calcular_matrices_lab(lista_parches, interleave_estimado):
    """Compara bordes Lab suavizados a lo largo del borde con sigma = d + 1."""
    bordes_rgb = (
        [parche[:, -1, :] for parche in lista_parches],
        [parche[:, 0, :] for parche in lista_parches],
        [parche[-1, :, :] for parche in lista_parches],
        [parche[0, :, :] for parche in lista_parches],
    )
    # Los ejes son pieza, posición a lo largo del borde y canal Lab.
    bordes = [gaussian(rgb2lab(np.stack(lado)), sigma=(0, interleave_estimado + 1),
                       channel_axis=-1, mode="nearest", preserve_range=True)
              for lado in bordes_rgb]
    matrices = []
    for borde_a, borde_b in ((bordes[0], bordes[1]), (bordes[2], bordes[3])):
        matriz = np.empty((len(lista_parches), len(lista_parches)))
        for i, borde in enumerate(borde_a):
            matriz[i] = np.mean(np.abs(borde - borde_b), axis=(1, 2))
        np.fill_diagonal(matriz, np.inf)
        matrices.append(matriz)
    return tuple(matrices)
