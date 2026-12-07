# tests de mosaico/compatibilidad.py
# se corren asi: python -m pytest

import os

import numpy as np
import pytest

from mosaico import compatibilidad
from mosaico import evaluacion
from mosaico import interleave
from mosaico import randomizador
from mosaico import utils


# ---------------
# costo baseline
# ---------------

def test_bordes_iguales_costo_cero():
    generador = np.random.default_rng(0)
    parche_a = generador.integers(0, 256, size=(20, 30, 3), dtype=np.uint8)
    parche_b = generador.integers(0, 256, size=(20, 30, 3), dtype=np.uint8)

    # la primera columna de b igual a la ultima columna de a
    parche_b[:, 0, :] = parche_a[:, -1, :]

    assert compatibilidad.costo_baseline(parche_a, parche_b, "horizontal") == 0.0


def test_costo_ejemplo_a_mano():
    # parches de 2 x 2: la ultima columna de a vale 10 y 20, la primera de b vale 0
    parche_a = np.zeros((2, 2, 3), dtype=np.uint8)
    parche_a[0, 1, :] = 10
    parche_a[1, 1, :] = 20
    parche_b = np.zeros((2, 2, 3), dtype=np.uint8)

    # diferencias: 10 en 3 canales y 20 en 3 canales -> (3*100 + 3*400) / 6 = 250
    assert compatibilidad.costo_baseline(parche_a, parche_b, "horizontal") == pytest.approx(250.0)


def test_sin_problema_de_uint8():
    # con uint8 0 - 255 daria 1 y no -255. el costo tiene que ser 255^2
    parche_negro = np.zeros((10, 10, 3), dtype=np.uint8)
    parche_blanco = np.full((10, 10, 3), 255, dtype=np.uint8)

    assert compatibilidad.costo_baseline(parche_negro, parche_blanco, "horizontal") == pytest.approx(255.0 ** 2)


def test_direccion_usa_el_borde_correcto():
    # a: ultima columna blanca (lo demas negro); b: todo negro
    parche_a = np.zeros((10, 10, 3), dtype=np.uint8)
    parche_a[:, -1, :] = 255
    parche_b = np.zeros((10, 10, 3), dtype=np.uint8)

    # horizontal compara la ultima columna de a (blanca) con b -> costo alto
    assert compatibilidad.costo_baseline(parche_a, parche_b, "horizontal") == pytest.approx(255.0 ** 2)

    # vertical compara la ultima fila de a: 9 pixeles negros y 1 blanco -> costo chico
    assert compatibilidad.costo_baseline(parche_a, parche_b, "vertical") == pytest.approx(255.0 ** 2 / 10)


def test_direccion_invalida():
    parche = np.zeros((10, 10, 3), dtype=np.uint8)
    with pytest.raises(ValueError):
        compatibilidad.costo_baseline(parche, parche, "diagonal")


# ---------------
# matrices de costo
# ---------------

def test_matrices_tamano_y_diagonal():
    generador = np.random.default_rng(1)
    lista_parches = []
    for i in range(5):
        lista_parches.append(generador.integers(0, 256, size=(12, 15, 3), dtype=np.uint8))

    costo_horizontal, costo_vertical = compatibilidad.calcular_matrices_costo(lista_parches, compatibilidad.costo_baseline)

    assert costo_horizontal.shape == (5, 5)
    assert costo_vertical.shape == (5, 5)

    for i in range(5):
        # la diagonal es infinito (un parche no es vecino de si mismo)
        assert costo_horizontal[i, i] == np.inf
        assert costo_vertical[i, i] == np.inf

    # cada valor es el costo del par
    assert costo_horizontal[1, 3] == compatibilidad.costo_baseline(lista_parches[1], lista_parches[3], "horizontal")
    assert costo_vertical[4, 0] == compatibilidad.costo_baseline(lista_parches[4], lista_parches[0], "vertical")


def test_baseline_en_imagen_real():
    # con d = 0 y una imagen con textura, el baseline casi siempre encuentra al vecino verdadero
    # (el ground truth se usa solo para el diagnostico)
    ruta = os.path.join(os.path.dirname(__file__), "..", "data", "originales", "mountain_flowers.jpg")
    imagen = utils.leer_imagen(ruta)
    caso = randomizador.generar_caso(imagen, 6, 6, 0, 7)

    interleave_estimado, diagnostico_d = interleave.estimar_interleave(caso["mosaico"], 6, 6)
    lista_parches = interleave.extraer_parches(caso["mosaico"], 6, 6, interleave_estimado)
    costo_horizontal, costo_vertical = compatibilidad.calcular_matrices_costo(lista_parches, compatibilidad.costo_baseline)

    diagnostico = evaluacion.diagnostico_compatibilidad(costo_horizontal, costo_vertical, caso["matriz_gt"])

    assert diagnostico["numero_adyacencias"] == 6 * 5 + 5 * 6
    assert diagnostico["porcentaje_primer_lugar"] >= 95.0


def test_lab_compara_bordes_orientados_y_suaviza_segun_interleave():
    a = np.zeros((12, 18, 3), dtype=np.uint8)
    derecha = np.zeros_like(a)
    abajo = np.zeros_like(a)
    a[::2, -1] = [255, 200, 100]
    a[-1, 1::2] = [40, 150, 255]
    derecha[:, 0] = a[:, -1]
    abajo[0] = a[-1]

    horizontal, vertical = compatibilidad.calcular_matrices_lab([a, derecha, abajo], 0)
    horizontal_ancha, _ = compatibilidad.calcular_matrices_lab([a, derecha, abajo], 5)

    assert horizontal[0, 1] == 0
    assert horizontal[1, 0] == 0
    assert vertical[0, 2] == 0
    assert vertical[0, 1] > 0
    assert horizontal[0, 2] > 0
    assert horizontal_ancha[0, 2] != horizontal[0, 2]
    assert np.all(np.isinf(np.diag(horizontal)))
    assert np.all(np.isinf(np.diag(vertical)))
