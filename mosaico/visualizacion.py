"""Interpolación de las franjas de una imagen ya ensamblada."""

import numpy as np

from mosaico import interleave, randomizador


def _vecinos_franja(tamano_celda, cantidad, d):
    franjas = np.array(interleave.posiciones_franjas(tamano_celda, cantidad, d))
    utiles = np.setdiff1d(np.arange(tamano_celda * cantidad), franjas)
    posicion = np.searchsorted(utiles, franjas)
    antes = utiles[np.maximum(posicion - 1, 0)]
    despues = utiles[np.minimum(posicion, utiles.size - 1)]
    distancia = despues - antes
    # En el borde externo ambas referencias apuntan al mismo píxel.
    peso = np.divide(franjas - antes, distancia, out=np.zeros(franjas.size), where=distancia > 0)
    return franjas, antes, despues, peso.astype(np.float32)


def interpolar_franjas(imagen, filas, columnas, d):
    """Rellena las franjas por geometría y devuelve una copia RGB uint8 del mismo tamaño."""
    if imagen.ndim != 3 or imagen.shape[2] != 3 or imagen.dtype != np.uint8:
        raise ValueError("La reconstrucción debe ser una imagen RGB de 8 bits")
    if filas < 1 or columnas < 1 or d not in randomizador.INTERLEAVES_VALIDOS:
        raise ValueError("Indica una grilla positiva y un interleave de 0, 1, 3 o 5")
    alto, ancho = interleave.calcular_tamano_celda(imagen, filas, columnas)
    if min(alto, ancho) <= d:
        raise ValueError("Cada celda debe tener píxeles útiles después de quitar el interleave")

    salida = imagen.copy()
    if d == 0:
        return salida

    x, izquierda, derecha, peso_x = _vecinos_franja(ancho, columnas, d)
    y, arriba, abajo, peso_y = _vecinos_franja(alto, filas, d)
    peso_x = peso_x[None, :, None]
    peso_y = peso_y[:, None, None]

    franjas_x = (1 - peso_x) * imagen[:, izquierda] + peso_x * imagen[:, derecha]
    salida[:, x] = np.rint(franjas_x)
    franjas_y = (1 - peso_y) * imagen[arriba] + peso_y * imagen[abajo]
    salida[y] = np.rint(franjas_y)

    # En los cruces se interpola en ambas direcciones y se redondea una sola vez.
    cruces = (1 - peso_y) * franjas_x[arriba] + peso_y * franjas_x[abajo]
    salida[np.ix_(y, x)] = np.rint(cruces)
    return salida
