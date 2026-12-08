import numpy as np
import pytest

from mosaico import visualizacion


@pytest.mark.parametrize("d", [0, 1, 3, 5])
def test_interpolacion_reproduce_un_plano_y_extiende_sus_bordes(d):
    filas, columnas = 2, 3
    alto_celda, ancho_celda = 9, 10
    y, x = np.indices((filas * alto_celda, columnas * ancho_celda))
    q = d // 2
    y_util = (y % alto_celda >= q) & (y % alto_celda < alto_celda - d + q)
    x_util = (x % ancho_celda >= q) & (x % ancho_celda < ancho_celda - d + q)
    util = y_util & x_util

    def plano(fila, columna):
        return np.stack((fila + 2 * columna, 2 * fila + columna, 3 * fila + columna), axis=-1).astype(np.uint8)

    mosaico = np.where(util[..., None], plano(y, x), 0)
    antes = mosaico.copy()
    salida = visualizacion.interpolar_franjas(mosaico, filas, columnas, d)
    esperado = plano(np.clip(y, q, y.shape[0] - (d - q) - 1), np.clip(x, q, x.shape[1] - (d - q) - 1))

    np.testing.assert_array_equal(salida, esperado)
    np.testing.assert_array_equal(salida[util], antes[util])
    np.testing.assert_array_equal(mosaico, antes)
    assert salida.dtype == np.uint8
    assert not np.shares_memory(salida, mosaico)


def test_cruce_usa_las_cuatro_esquinas_de_los_parches():
    mosaico = np.zeros((12, 14, 3), dtype=np.uint8)
    mosaico[1:4, 1:5] = [0, 64, 128]
    mosaico[1:4, 8:12] = [64, 128, 64]
    mosaico[7:10, 1:5] = [128, 128, 0]
    mosaico[7:10, 8:12] = [192, 0, 128]

    interpolada = visualizacion.interpolar_franjas(mosaico, 2, 2, 3)

    np.testing.assert_array_equal(interpolada[4, 5], [48, 84, 92])
    np.testing.assert_array_equal(interpolada[5, 6], [96, 80, 80])
    np.testing.assert_array_equal(interpolada[11, 13], [192, 0, 128])
