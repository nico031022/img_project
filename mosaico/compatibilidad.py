# compatibilidad entre parches
# para cada par (a, b) se calcula un costo: mientras mas chico, mas probable que b vaya pegado a a
#   horizontal: b a la derecha de a
#   vertical:   b abajo de a
# aca esta el baseline (MSE entre los bordes que se tocan)

import numpy as np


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
