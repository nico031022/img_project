# tests de mosaico/evaluacion.py y del script evaluar.py
# se corren asi: python -m pytest

import os
import subprocess
import sys

import numpy as np
import pytest

from mosaico import evaluacion
from mosaico import randomizador
from mosaico import utils


# ground truth chico de 2 x 3 para los ejemplos a mano
MATRIZ_GT = np.array([[0, 1, 2],
                      [3, 4, 5]])
# en esta matriz hay 7 adyacencias: 2*2 horizontales + 1*3 verticales


# ---------------
# ejemplos a mano
# ---------------

def test_resultado_perfecto():
    resultado = evaluacion.evaluar_caso(MATRIZ_GT, MATRIZ_GT)

    assert resultado["a_pos"] == 1.0
    assert resultado["a_adj"] == 1.0
    assert resultado["completo"] == True
    assert resultado["es_permutacion"] == True


def test_dos_parches_cambiados():
    # el 0 y el 1 cambiados de lugar
    matriz_estimada = np.array([[1, 0, 2],
                                [3, 4, 5]])
    resultado = evaluacion.evaluar_caso(matriz_estimada, MATRIZ_GT)

    # 4 de 6 parches en su lugar
    assert resultado["a_pos"] == pytest.approx(4 / 6)
    # solo quedan bien 3-4, 4-5 (horizontales) y 2-5 (vertical)
    assert resultado["a_adj"] == pytest.approx(3 / 7)
    assert resultado["completo"] == False


def test_todo_corrido_una_columna():
    # todo corrido una columna a la derecha (la ultima columna paso al principio)
    matriz_estimada = np.array([[2, 0, 1],
                                [5, 3, 4]])
    resultado = evaluacion.evaluar_caso(matriz_estimada, MATRIZ_GT)

    # ningun parche en su celda...
    assert resultado["a_pos"] == 0.0
    # pero siguen siendo vecinos 0-1 y 3-4 (horizontales) y las 3 verticales
    assert resultado["a_adj"] == pytest.approx(5 / 7)


def test_espejo_horizontal():
    # izquierda y derecha al reves: las horizontales quedan con la direccion contraria
    matriz_estimada = np.array([[2, 1, 0],
                                [5, 4, 3]])
    resultado = evaluacion.evaluar_caso(matriz_estimada, MATRIZ_GT)

    # solo la columna del medio queda en su lugar
    assert resultado["a_pos"] == pytest.approx(2 / 6)
    # las horizontales no cuentan (direccion al reves), las 3 verticales si
    assert resultado["a_adj"] == pytest.approx(3 / 7)


def test_numero_de_adyacencias():
    # 4 x 6: N_adj = 4*5 + 3*6 = 38
    matriz = np.arange(24).reshape(4, 6)
    adyacencias = evaluacion.sacar_adyacencias(matriz)
    assert len(adyacencias) == 38


def test_tamanos_distintos():
    with pytest.raises(ValueError):
        evaluacion.evaluar_caso(np.zeros((2, 3), dtype=int), np.zeros((3, 2), dtype=int))


def test_parches_repetidos():
    # el 0 aparece dos veces y falta el 1: se evalua igual pero no es permutacion
    matriz_estimada = np.array([[0, 0, 2],
                                [3, 4, 5]])
    resultado = evaluacion.evaluar_caso(matriz_estimada, MATRIZ_GT)

    assert resultado["a_pos"] == pytest.approx(5 / 6)
    assert resultado["es_permutacion"] == False


def test_interleave_correcto():
    resultado = evaluacion.evaluar_caso(MATRIZ_GT, MATRIZ_GT, 3, 3)
    assert resultado["interleave_correcto"] == True

    resultado = evaluacion.evaluar_caso(MATRIZ_GT, MATRIZ_GT, 1, 3)
    assert resultado["interleave_correcto"] == False


def test_resumir():
    matriz_mala = np.array([[1, 0, 2],
                            [3, 4, 5]])
    lista_resultados = [evaluacion.evaluar_caso(MATRIZ_GT, MATRIZ_GT),
                        evaluacion.evaluar_caso(matriz_mala, MATRIZ_GT)]

    resumen = evaluacion.resumir(lista_resultados)

    assert resumen["numero_casos"] == 2
    assert resumen["casos_completos"] == 1
    assert resumen["tasa_exito"] == 0.5
    assert resumen["a_pos_promedio"] == pytest.approx((1 + 4 / 6) / 2)
    assert resumen["a_adj_promedio"] == pytest.approx((1 + 3 / 7) / 2)


# ----------------
# diagnostico de compatibilidad
# ----------------

def crear_costos_ideales(matriz_gt):
    # costos donde el vecino verdadero siempre cuesta 0 y cualquier otro cuesta 1
    numero_parches = matriz_gt.size
    costo_horizontal = np.ones((numero_parches, numero_parches))
    costo_vertical = np.ones((numero_parches, numero_parches))
    for i in range(numero_parches):
        costo_horizontal[i, i] = np.inf
        costo_vertical[i, i] = np.inf

    for direccion, parche_a, parche_b in evaluacion.sacar_adyacencias(matriz_gt):
        if direccion == "horizontal":
            costo_horizontal[parche_a, parche_b] = 0
        else:
            costo_vertical[parche_a, parche_b] = 0

    return costo_horizontal, costo_vertical


def test_diagnostico_costo_ideal():
    costo_horizontal, costo_vertical = crear_costos_ideales(MATRIZ_GT)
    diagnostico = evaluacion.diagnostico_compatibilidad(costo_horizontal, costo_vertical, MATRIZ_GT)

    assert diagnostico["numero_adyacencias"] == 7
    assert diagnostico["porcentaje_primer_lugar"] == 100.0
    assert diagnostico["lugar_promedio"] == 1.0


def test_diagnostico_un_error():
    # a la derecha del 0 va el 1, pero ahora el 2 cuesta menos
    costo_horizontal, costo_vertical = crear_costos_ideales(MATRIZ_GT)
    costo_horizontal[0, 2] = -1
    diagnostico = evaluacion.diagnostico_compatibilidad(costo_horizontal, costo_vertical, MATRIZ_GT)

    # de las 7 adyacencias solo 0-1 queda en segundo lugar
    assert sorted(diagnostico["lugares"]) == [1, 1, 1, 1, 1, 1, 2]
    assert diagnostico["porcentaje_primer_lugar"] == pytest.approx(100.0 * 6 / 7)


def test_diagnostico_empate_cuenta_en_contra():
    # si todos los candidatos cuestan lo mismo, el costo no distingue nada
    costo_horizontal = np.ones((6, 6))
    costo_vertical = np.ones((6, 6))
    for i in range(6):
        costo_horizontal[i, i] = np.inf
        costo_vertical[i, i] = np.inf

    diagnostico = evaluacion.diagnostico_compatibilidad(costo_horizontal, costo_vertical, MATRIZ_GT)

    # hay 5 candidatos empatados, asi que el vecino verdadero queda en el lugar 5
    assert diagnostico["porcentaje_primer_lugar"] == 0.0
    assert diagnostico["lugar_promedio"] == 5.0


# ----------------
# de punta a punta
# ----------------

def test_script_evaluar(tmp_path):
    # randomizador -> resultados inventados -> evaluar.py
    # (aca el "resultado" se arma con el ground truth, solo para probar la evaluacion)
    carpeta_casos = str(tmp_path / "casos")
    carpeta_gt = str(tmp_path / "gt")
    carpeta_resultados = str(tmp_path / "resultados")

    generador = np.random.default_rng(0)
    imagen = generador.integers(1, 256, size=(830, 905, 3), dtype=np.uint8)

    # caso 1: resultado perfecto
    caso = randomizador.generar_caso(imagen, 4, 5, 3, 1)
    randomizador.guardar_caso("caso_1", caso, "prueba.png", carpeta_casos, carpeta_gt)
    utils.guardar_resultado(os.path.join(carpeta_resultados, "caso_1.json"), caso["matriz_gt"], 3)

    # caso 2: dos parches cambiados y d equivocado
    caso = randomizador.generar_caso(imagen, 4, 5, 3, 2)
    randomizador.guardar_caso("caso_2", caso, "prueba.png", carpeta_casos, carpeta_gt)
    matriz_mala = caso["matriz_gt"].copy()
    matriz_mala[0, 0] = caso["matriz_gt"][0, 1]
    matriz_mala[0, 1] = caso["matriz_gt"][0, 0]
    utils.guardar_resultado(os.path.join(carpeta_resultados, "caso_2.json"), matriz_mala, 1)

    # correr el script como se haria en la terminal
    carpeta_repo = os.path.join(os.path.dirname(__file__), "..")
    proceso = subprocess.run([sys.executable, "evaluar.py", carpeta_resultados, "--carpeta_gt", carpeta_gt],
                             cwd=carpeta_repo, capture_output=True, text=True)

    assert proceso.returncode == 0, proceso.stderr
    assert "casos evaluados: 2" in proceso.stdout
    assert "tasa de exito (A_pos = 1): 1 de 2" in proceso.stdout
