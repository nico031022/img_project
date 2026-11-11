# tests de mosaico/interleave.py
# se corren desde la carpeta principal de repo con: python -m pytest

import os

import numpy as np
import pytest

from mosaico import interleave
from mosaico import randomizador
from mosaico import utils


CARPETA_ORIGINALES = os.path.join(os.path.dirname(__file__), "..", "data", "originales")

# grillas (R, C) que se prueban en los tests grandes
GRILLAS = [(4, 4), (4, 9), (6, 7), (9, 4), (9, 9)]


# ----------------
# funciones de ayuda
# ----------------

def leer_original(nombre):
    ruta = os.path.join(CARPETA_ORIGINALES, nombre)
    return utils.leer_imagen(ruta)


def revisar_imagen(imagen):
    # generar casos con todos los interleaves y las grillas de GRILLAS
    # y devolver cuantos casos se probaron y en cuales se equivoco
    numero_casos = 0
    errores = []
    for interleave_real in [0, 1, 3, 5]:
        for num_filas, num_columnas in GRILLAS:
            semilla = num_filas * 10 + num_columnas + interleave_real
            try:
                caso = randomizador.generar_caso(imagen, num_filas, num_columnas, interleave_real, semilla)
            except ValueError:
                # configuracion no valida para esta imagen (parches muy chicos o muy grandes)
                continue

            numero_casos = numero_casos + 1
            interleave_estimado, diagnostico = interleave.estimar_interleave(caso["mosaico"], num_filas, num_columnas)
            if interleave_estimado != interleave_real:
                errores.append((num_filas, num_columnas, interleave_real, interleave_estimado))

    return numero_casos, errores


# -----------------
# funciones simples
# -----------------

def test_posiciones_franjas_ejemplo_a_mano():
    # celdas de 10 px y 2 celdas
    assert interleave.posiciones_franjas(10, 2, 0) == []
    assert interleave.posiciones_franjas(10, 2, 1) == [9, 19]
    assert interleave.posiciones_franjas(10, 2, 3) == [0, 8, 9, 10, 18, 19]
    assert interleave.posiciones_franjas(10, 2, 5) == [0, 1, 7, 8, 9, 10, 11, 17, 18, 19]


def test_tamano_celda():
    mosaico = np.zeros((1200, 1596, 3), dtype=np.uint8)
    alto_celda, ancho_celda = interleave.calcular_tamano_celda(mosaico, 5, 6)
    assert alto_celda == 240
    assert ancho_celda == 266


def test_tamano_celda_no_divide():
    # 1201 no se puede dividir en 5 filas
    mosaico = np.zeros((1201, 1596, 3), dtype=np.uint8)
    with pytest.raises(ValueError):
        interleave.calcular_tamano_celda(mosaico, 5, 6)


def test_porcentaje_ceros_ejemplo_chico():
    # mosaico de 4 x 4 todo negro, menos un pixel
    mosaico = np.zeros((4, 4, 3), dtype=np.uint8)
    mosaico[3, 3, :] = 9

    # fila 0 (4 pixeles) + columna 3 sin repetir el cruce (3 pixeles) = 7 pixeles, 6 en cero
    assert interleave.porcentaje_ceros(mosaico, [0], [3]) == pytest.approx(100.0 * 6 / 7)

    # un pixel con solo un canal distinto de 0 ya no cuenta como negro
    mosaico[0, 0, 1] = 5
    assert interleave.porcentaje_ceros(mosaico, [0], []) == pytest.approx(75.0)


def test_diagnostico():
    # con d real = 3: los candidatos 1 y 3 tienen que dar 100 % y el 5 menos de 100 %
    imagen = leer_original("mountain_flowers.jpg")
    caso = randomizador.generar_caso(imagen, 5, 6, 3, 1)

    interleave_estimado, diagnostico = interleave.estimar_interleave(caso["mosaico"], 5, 6)

    assert interleave_estimado == 3
    assert diagnostico[1] == 100.0
    assert diagnostico[3] == 100.0
    assert diagnostico[5] < 100.0


# -----------------
# estimar d
# -----------------

def test_estima_bien_en_todas_las_imagenes():
    # todas las imagenes de data/originales, con los 4 interleaves y varias grillas
    # incluye easter_eggs_black.jpg, que tiene mucho negro de verdad (cerca de 60 % de pixeles en 0)
    nombres = []
    for nombre in sorted(os.listdir(CARPETA_ORIGINALES)):
        if nombre.endswith(".jpg"):
            nombres.append(nombre)

    total_casos = 0
    for nombre in nombres:
        imagen = leer_original(nombre)
        numero_casos, errores = revisar_imagen(imagen)
        total_casos = total_casos + numero_casos
        assert errores == [], nombre + ": " + str(errores)

    # revisar que de verdad se probaron hartos casos
    assert total_casos > 100


def test_lineas_y_bloques_negros():
    # imagen inventada con lineas y un bloque grande exactamente en 0
    generador = np.random.default_rng(0)
    imagen = generador.integers(1, 256, size=(900, 1200, 3), dtype=np.uint8)

    imagen[100, :, :] = 0               # una linea horizontal negra
    imagen[:, 300:303, :] = 0           # una linea vertical negra de 3 px
    imagen[400:800, 100:700, :] = 0     # un bloque negro grande (como un 22 % de la imagen)

    numero_casos, errores = revisar_imagen(imagen)

    assert numero_casos > 0
    assert errores == []


def test_trampa_bordes_negros():
    # trampa: todos los parches tienen negras justo las filas que d = 5 tiene de mas,
    # pero las columnas no. si solo se revisaran las filas, diria d = 5
    # 900 / 4 = 225 y 1200 / 4 = 300, asi que el recorte es la imagen completa
    generador = np.random.default_rng(1)
    imagen = generador.integers(1, 256, size=(900, 1200, 3), dtype=np.uint8)

    # con d = 3 cada parche empieza en la fila 1 de su celda y mide 222 filas
    # la fila 1 y la fila 222 de cada celda son las que d = 5 tiene de mas
    for fila in range(4):
        imagen[fila * 225 + 1, :, :] = 0
        imagen[fila * 225 + 222, :, :] = 0

    caso = randomizador.generar_caso(imagen, 4, 4, 3, 5)
    interleave_estimado, diagnostico = interleave.estimar_interleave(caso["mosaico"], 4, 4)

    assert interleave_estimado == 3
    assert diagnostico[5] < 100.0


def test_imagen_oscurecida():
    # oscurecer manhattan_night para que la mayor parte quede exactamente en 0
    imagen = leer_original("manhattan_night.jpg")
    imagen_oscura = imagen.astype(int) - 30
    imagen_oscura[imagen_oscura < 0] = 0
    imagen_oscura = imagen_oscura.astype(np.uint8)

    # revisar que de verdad quedo casi toda negra
    porcentaje_negro = 100.0 * np.mean(np.all(imagen_oscura == 0, axis=2))
    assert porcentaje_negro > 80

    numero_casos, errores = revisar_imagen(imagen_oscura)

    assert numero_casos > 0
    assert errores == []


# -----------------
# sacar parches
# -----------------

def test_parches_extraidos_coinciden_con_los_originales():
    # estimar d, sacar los parches del mosaico y comparar con los parches del recorte
    # (el ground truth se usa solo aca en el test, para saber cual corresponde a cual)
    imagen = leer_original("torii_gates.jpg")
    num_filas = 6
    num_columnas = 7
    caso = randomizador.generar_caso(imagen, num_filas, num_columnas, 5, 99)

    interleave_estimado, diagnostico = interleave.estimar_interleave(caso["mosaico"], num_filas, num_columnas)
    parches_entrada = interleave.extraer_parches(caso["mosaico"], num_filas, num_columnas, interleave_estimado)
    parches_originales = randomizador.sacar_parches(caso["imagen_recortada"], num_filas, num_columnas, 5)

    assert interleave_estimado == 5
    assert len(parches_entrada) == num_filas * num_columnas

    for fila in range(num_filas):
        for columna in range(num_columnas):
            numero_original = utils.posicion_a_numero(fila, columna, num_columnas)
            numero_celda = caso["matriz_gt"][fila, columna]
            assert np.array_equal(parches_entrada[numero_celda], parches_originales[numero_original])
