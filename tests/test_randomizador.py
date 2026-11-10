import json
import os

import numpy as np
import pytest

from mosaico import randomizador
from mosaico import utils


# ----------------
# funcion de ayuda
# ----------------

def crear_imagen_prueba(alto, ancho):
    # imagen con valores entre 1 y 255 (sin ceros)
    # asi cualquier cero en el mosaico tiene que venir del interleave
    generador = np.random.default_rng(0)
    imagen = generador.integers(1, 256, size=(alto, ancho, 3), dtype=np.uint8)
    return imagen


def armar_sin_desordenar(imagen, num_filas, num_columnas, interleave):
    # hacer todos los pasos de la parte a con el orden original (0, 1, 2, ...)
    alto_celda, ancho_celda, alto_parche, ancho_parche = randomizador.validar_configuracion(
        imagen.shape[0], imagen.shape[1], num_filas, num_columnas, interleave)

    imagen_recortada = randomizador.recorte_centrado(imagen, num_filas * alto_celda, num_columnas * ancho_celda)
    lista_parches = randomizador.sacar_parches(imagen_recortada, num_filas, num_columnas, interleave)

    orden = list(range(num_filas * num_columnas))
    mosaico = randomizador.armar_mosaico(lista_parches, orden, num_filas, num_columnas, interleave)
    return imagen_recortada, mosaico


def crear_mascara_parches(num_filas, num_columnas, alto_celda, ancho_celda, interleave):
    # mascara con True donde van los parches y False en las franjas del interleave
    margen_antes, margen_despues = randomizador.calcular_margenes(interleave)
    alto_parche = alto_celda - interleave
    ancho_parche = ancho_celda - interleave

    mascara = np.zeros((num_filas * alto_celda, num_columnas * ancho_celda), dtype=bool)
    for fila in range(num_filas):
        for columna in range(num_columnas):
            fila_inicio = fila * alto_celda + margen_antes
            columna_inicio = columna * ancho_celda + margen_antes
            mascara[fila_inicio:fila_inicio + alto_parche, columna_inicio:columna_inicio + ancho_parche] = True

    return mascara


# --------------
# validar config
# --------------

def test_rechaza_interleave_invalido():
    with pytest.raises(ValueError):
        randomizador.validar_configuracion(1200, 1600, 5, 6, 2)


def test_rechaza_filas_y_columnas_fuera_de_rango():
    with pytest.raises(ValueError):
        randomizador.validar_configuracion(1200, 1600, 3, 6, 0)
    with pytest.raises(ValueError):
        randomizador.validar_configuracion(1200, 1600, 10, 6, 0)
    with pytest.raises(ValueError):
        randomizador.validar_configuracion(1200, 1600, 5, 3, 0)
    with pytest.raises(ValueError):
        randomizador.validar_configuracion(1200, 1600, 5, 10, 0)


def test_rechaza_parches_muy_chicos():
    # 600 // 9 = 66 y con d = 5 el parche queda de 61 < 64
    with pytest.raises(ValueError):
        randomizador.validar_configuracion(600, 600, 9, 9, 5)


def test_rechaza_parches_muy_grandes():
    # 2100 // 4 = 525 > 512
    with pytest.raises(ValueError):
        randomizador.validar_configuracion(2100, 2100, 4, 4, 0)


def test_configuracion_del_ejemplo():
    # H0 = 1200, W0 = 1600, R = 5, C = 6, d = 3
    alto_celda, ancho_celda, alto_parche, ancho_parche = randomizador.validar_configuracion(1200, 1600, 5, 6, 3)
    assert alto_celda == 240
    assert ancho_celda == 266
    assert alto_parche == 237
    assert ancho_parche == 263


def test_margenes():
    # (ceros antes, ceros despues) para cada interleave
    assert randomizador.calcular_margenes(0) == (0, 0)
    assert randomizador.calcular_margenes(1) == (0, 1)
    assert randomizador.calcular_margenes(3) == (1, 2)
    assert randomizador.calcular_margenes(5) == (2, 3)


# -----------------
# recorte y mosaico
# -----------------

def test_recorte_centrado():
    # en el canal 0 va el numero de fila y en el canal 1 el de columna
    imagen = np.zeros((11, 15, 3), dtype=np.uint8)
    for fila in range(11):
        for columna in range(15):
            imagen[fila, columna, 0] = fila
            imagen[fila, columna, 1] = columna

    imagen_recortada = randomizador.recorte_centrado(imagen, 6, 8)

    # (11 - 6) // 2 = 2 y (15 - 8) // 2 = 3
    assert imagen_recortada.shape == (6, 8, 3)
    assert imagen_recortada[0, 0, 0] == 2
    assert imagen_recortada[0, 0, 1] == 3


def test_tamano_del_mosaico():
    imagen = crear_imagen_prueba(1203, 1610)
    imagen_recortada, mosaico = armar_sin_desordenar(imagen, 5, 6, 3)

    # 1203 // 5 = 240 y 1610 // 6 = 268
    assert mosaico.shape == (5 * 240, 6 * 268, 3)
    assert mosaico.shape == imagen_recortada.shape
    assert mosaico.dtype == np.uint8


def test_interleave_es_cero_y_parches_en_su_lugar():
    # con una imagen toda blanca el mosaico hay que ser 255 en los parches y 0 en las franjas
    # si un parche queda corrido o queda algo en las franjas, este test falla
    imagen_blanca = np.full((400, 500, 3), 255, dtype=np.uint8)

    for interleave in [0, 1, 3, 5]:
        imagen_recortada, mosaico = armar_sin_desordenar(imagen_blanca, 4, 5, interleave)

        # 400 // 4 = 100 y 500 // 5 = 100
        mascara = crear_mascara_parches(4, 5, 100, 100, interleave)
        esperado = np.zeros((400, 500, 3), dtype=np.uint8)
        esperado[mascara] = 255

        assert np.array_equal(mosaico, esperado)


def test_sin_desordenar_d0_es_igual_al_recorte():
    # sin interleave y sin desordenar, el mosaico tiene que ser igual a la imagen recortada
    imagen = crear_imagen_prueba(830, 905)
    imagen_recortada, mosaico = armar_sin_desordenar(imagen, 4, 4, 0)

    assert np.array_equal(mosaico, imagen_recortada)


def test_sin_desordenar_con_interleave():
    # con d = 5: en los parches tiene que quedar lo mismo que en el recorte, y en las franjas 0
    imagen = crear_imagen_prueba(830, 905)
    imagen_recortada, mosaico = armar_sin_desordenar(imagen, 4, 4, 5)

    # 830 // 4 = 207 y 905 // 4 = 226
    mascara = crear_mascara_parches(4, 4, 207, 226, 5)

    assert np.array_equal(mosaico[mascara], imagen_recortada[mascara])
    assert np.all(mosaico[~mascara] == 0)


def test_orden_cambia_las_celdas():
    # si se intercambian los dos primeros valores de orden,
    # en la celda 0 tiene que quedar el parche 1 y en la celda 1 el parche 0
    imagen = crear_imagen_prueba(830, 905)
    num_filas = 4
    num_columnas = 4
    interleave = 3

    alto_celda, ancho_celda, alto_parche, ancho_parche = randomizador.validar_configuracion(
        imagen.shape[0], imagen.shape[1], num_filas, num_columnas, interleave)
    imagen_recortada = randomizador.recorte_centrado(imagen, num_filas * alto_celda, num_columnas * ancho_celda)
    lista_parches = randomizador.sacar_parches(imagen_recortada, num_filas, num_columnas, interleave)

    orden = list(range(num_filas * num_columnas))
    orden[0] = 1
    orden[1] = 0
    mosaico = randomizador.armar_mosaico(lista_parches, orden, num_filas, num_columnas, interleave)

    margen_antes, margen_despues = randomizador.calcular_margenes(interleave)

    # celda 0 (fila 0, columna 0)
    celda_0 = mosaico[margen_antes:margen_antes + alto_parche,
                      margen_antes:margen_antes + ancho_parche]
    assert np.array_equal(celda_0, lista_parches[1])

    # celda 1 (fila 0, columna 1)
    columna_inicio = ancho_celda + margen_antes
    celda_1 = mosaico[margen_antes:margen_antes + alto_parche,
                      columna_inicio:columna_inicio + ancho_parche]
    assert np.array_equal(celda_1, lista_parches[0])


def test_con_imagen_real():
    # probar todo con una de las imagenes de data/originales
    carpeta_tests = os.path.dirname(__file__)
    ruta = os.path.join(carpeta_tests, "..", "data", "originales", "mountain_flowers.jpg")
    imagen = utils.leer_imagen(ruta)

    imagen_recortada, mosaico = armar_sin_desordenar(imagen, 5, 6, 3)

    # 1069 // 5 = 213 y 1600 // 6 = 266
    assert mosaico.shape == (5 * 213, 6 * 266, 3)


# -----------------
# parte b
# -----------------

def test_matriz_gt_ejemplo_a_mano():
    # 2 x 2 con orden = [2, 0, 3, 1]
    # celda 0 tiene el parche 2 -> va en (1, 0) -> P_GT[1, 0] = 0
    # celda 1 tiene el parche 0 -> va en (0, 0) -> P_GT[0, 0] = 1
    # celda 2 tiene el parche 3 -> va en (1, 1) -> P_GT[1, 1] = 2
    # celda 3 tiene el parche 1 -> va en (0, 1) -> P_GT[0, 1] = 3
    matriz_gt = randomizador.calcular_matriz_gt([2, 0, 3, 1], 2, 2)
    assert np.array_equal(matriz_gt, np.array([[1, 3], [0, 2]]))


def test_misma_semilla_mismo_caso():
    imagen = crear_imagen_prueba(830, 905)
    caso_1 = randomizador.generar_caso(imagen, 4, 5, 3, 42)
    caso_2 = randomizador.generar_caso(imagen, 4, 5, 3, 42)

    assert np.array_equal(caso_1["mosaico"], caso_2["mosaico"])
    assert np.array_equal(caso_1["matriz_gt"], caso_2["matriz_gt"])
    assert caso_1["ancla"] == caso_2["ancla"]


def test_distinta_semilla_distinto_caso():
    imagen = crear_imagen_prueba(830, 905)
    caso_1 = randomizador.generar_caso(imagen, 4, 5, 3, 42)
    caso_2 = randomizador.generar_caso(imagen, 4, 5, 3, 43)

    assert not np.array_equal(caso_1["matriz_gt"], caso_2["matriz_gt"])


def test_matriz_gt_es_permutacion():
    # cada celda de la entrada tiene que aparecer una sola vez en P_GT
    imagen = crear_imagen_prueba(1200, 1600)
    caso = randomizador.generar_caso(imagen, 6, 7, 1, 7)

    numeros = sorted(caso["matriz_gt"].flatten().tolist())
    assert numeros == list(range(6 * 7))


def test_gt_permite_reconstruir():
    # mover cada parche desde la celda que dice P_GT hasta su posicion original
    # debe dar lo mismo que el mosaico sin desordenar
    imagen = crear_imagen_prueba(830, 905)
    num_filas = 4
    num_columnas = 5
    interleave = 5
    caso = randomizador.generar_caso(imagen, num_filas, num_columnas, interleave, 123)

    imagen_recortada, mosaico_ordenado = armar_sin_desordenar(imagen, num_filas, num_columnas, interleave)

    # sacar los parches del mosaico desordenado, quedan en el orden de las celdas de entrada
    parches_entrada = randomizador.sacar_parches(caso["mosaico"], num_filas, num_columnas, interleave)

    # en la posicion k tiene que ir el parche de la celda P_GT[k]
    orden_reconstruido = []
    for fila in range(num_filas):
        for columna in range(num_columnas):
            orden_reconstruido.append(caso["matriz_gt"][fila, columna])

    mosaico_reconstruido = randomizador.armar_mosaico(parches_entrada, orden_reconstruido,
                                                      num_filas, num_columnas, interleave)
    assert np.array_equal(mosaico_reconstruido, mosaico_ordenado)


def test_ancla_coincide_con_gt():
    # P_GT en la posicion de destino del ancla tiene que ser la celda de origen del ancla
    imagen = crear_imagen_prueba(830, 905)
    num_columnas = 5

    for semilla in range(10):
        caso = randomizador.generar_caso(imagen, 4, num_columnas, 3, semilla)
        posicion_entrada, posicion_original = caso["ancla"]

        numero_celda = utils.posicion_a_numero(posicion_entrada[0], posicion_entrada[1], num_columnas)
        assert caso["matriz_gt"][posicion_original[0], posicion_original[1]] == numero_celda


def test_guardar_caso(tmp_path):
    imagen = crear_imagen_prueba(830, 905)
    caso = randomizador.generar_caso(imagen, 4, 5, 3, 42)

    carpeta_casos = str(tmp_path / "casos")
    carpeta_gt = str(tmp_path / "gt")
    randomizador.guardar_caso("prueba", caso, "imagen_prueba.png", carpeta_casos, carpeta_gt)

    # lo que ve el ensamblador: solo filas, columnas y ancla (nada de d ni de P_GT)
    with open(os.path.join(carpeta_casos, "prueba.json")) as archivo:
        info_caso = json.load(archivo)
    assert sorted(info_caso.keys()) == ["ancla", "columnas", "filas"]

    # el ancla guardada parte en 1
    ancla_esperada = utils.ancla_a_externo(caso["ancla"])
    assert info_caso["ancla"] == [list(ancla_esperada[0]), list(ancla_esperada[1])]

    # el ground truth va en otra carpeta y tambien parte en 1
    with open(os.path.join(carpeta_gt, "prueba.json")) as archivo:
        info_gt = json.load(archivo)
    assert info_gt["interleave"] == 3
    matriz_gt_guardada = np.array(info_gt["matriz_gt"])
    assert np.array_equal(matriz_gt_guardada, caso["matriz_gt"] + 1)

    # el png se lee igual que el mosaico, con las franjas en 0
    mosaico_leido = utils.leer_imagen(os.path.join(carpeta_casos, "prueba.png"))
    assert np.array_equal(mosaico_leido, caso["mosaico"])

    # imagen de referencia sin desordenar
    assert os.path.exists(os.path.join(carpeta_gt, "prueba_ref.png"))
