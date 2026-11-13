# tests de mosaico/utils.py
# se corren desde la carpeta principal de repo con: python -m pytest

import json

import numpy as np
import pytest

from mosaico import utils


def test_posicion_y_numero_ida_y_vuelta():
    num_filas = 4
    num_columnas = 6
    numeros_vistos = []

    for fila in range(num_filas):
        for columna in range(num_columnas):
            numero = utils.posicion_a_numero(fila, columna, num_columnas)
            fila_vuelta, columna_vuelta = utils.numero_a_posicion(numero, num_columnas)

            assert fila_vuelta == fila
            assert columna_vuelta == columna
            numeros_vistos.append(numero)

    # cada parche tiene que tener un numero distinto, de 0 a R*C-1
    assert sorted(numeros_vistos) == list(range(num_filas * num_columnas))


def test_ejemplo_del_readme():
    # R = 4, C = 6, ancla (2, 3) -> (4, 1) con la convencion del enunciado
    num_columnas = 6
    ancla = ((2, 3), (4, 1))

    origen, destino = utils.ancla_a_interno(ancla)
    assert origen == (1, 2)
    assert destino == (3, 0)

    numero_interno = utils.posicion_a_numero(origen[0], origen[1], num_columnas)
    assert numero_interno == 8

    # con la formula del enunciado: k = (r_s - 1) * C + c_s = 9
    numero_externo = (2 - 1) * num_columnas + 3
    assert numero_externo == numero_interno + 1


def test_ancla_ida_y_vuelta():
    ancla = ((2, 3), (4, 1))
    ancla_interna = utils.ancla_a_interno(ancla)
    assert utils.ancla_a_externo(ancla_interna) == ancla


def test_matriz_orden_ida_y_vuelta():
    matriz_orden = np.arange(24).reshape(4, 6)

    matriz_externa = utils.matriz_orden_a_externo(matriz_orden)
    assert matriz_externa.min() == 1
    assert matriz_externa.max() == 24

    matriz_de_vuelta = utils.matriz_orden_a_interno(matriz_externa)
    assert np.array_equal(matriz_de_vuelta, matriz_orden)


def test_guardar_y_leer_imagen(tmp_path):
    # tmp_path es una carpeta temporal que crea pytest
    generador = np.random.default_rng(0)
    imagen = generador.integers(0, 256, size=(40, 60, 3), dtype=np.uint8)

    ruta = str(tmp_path / "prueba.png")
    utils.guardar_imagen(ruta, imagen)
    imagen_leida = utils.leer_imagen(ruta)

    # png no tiene perdida, asi que tiene que quedar igual
    assert imagen_leida.shape == (40, 60, 3)
    assert np.array_equal(imagen_leida, imagen)


def test_leer_imagen_saca_canal_alpha(tmp_path):
    generador = np.random.default_rng(0)
    imagen_rgba = generador.integers(0, 256, size=(40, 60, 4), dtype=np.uint8)

    ruta = str(tmp_path / "prueba_alpha.png")
    utils.guardar_imagen(ruta, imagen_rgba)
    imagen_leida = utils.leer_imagen(ruta)

    assert imagen_leida.shape == (40, 60, 3)
    assert np.array_equal(imagen_leida, imagen_rgba[:, :, 0:3])


def test_leer_imagen_rechaza_gris(tmp_path):
    imagen_gris = np.zeros((40, 60), dtype=np.uint8)
    imagen_gris[10:20, 10:20] = 200

    ruta = str(tmp_path / "prueba_gris.png")
    utils.guardar_imagen(ruta, imagen_gris)

    with pytest.raises(ValueError):
        utils.leer_imagen(ruta)



def test_guardar_y_leer_resultado(tmp_path):
    matriz_estimada = np.array([[2, 0], [1, 3]])
    ruta = str(tmp_path / "resultados" / "prueba.json")
    utils.guardar_resultado(ruta, matriz_estimada, 3)

    # en el archivo la matriz queda partiendo en 1
    with open(ruta) as archivo:
        contenido = json.load(archivo)
    assert contenido["matriz_estimada"] == [[3, 1], [2, 4]]
    assert contenido["interleave_estimado"] == 3

    # al leerla vuelve a partir en 0
    matriz_leida, interleave_leido = utils.leer_resultado(ruta)
    assert np.array_equal(matriz_leida, matriz_estimada)
    assert interleave_leido == 3
