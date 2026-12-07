from itertools import combinations

import numpy as np
import pytest

from mosaico import ensamblador, randomizador, utils


def test_orden_con_ancla_interior_en_grilla_rectangular():
    filas, columnas = 4, 5
    esperado = np.random.default_rng(7).permutation(filas * columnas).reshape(filas, columnas)
    horizontal = np.full((esperado.size, esperado.size), 10.0)
    vertical = horizontal.copy()
    horizontal[esperado[:, :-1], esperado[:, 1:]] = 0
    vertical[esperado[:-1, :], esperado[1:, :]] = 0
    np.fill_diagonal(horizontal, np.inf)
    np.fill_diagonal(vertical, np.inf)
    destino = (1, 2)
    origen = utils.numero_a_posicion(int(esperado[destino]), columnas)

    orden = ensamblador.resolver_orden(horizontal, vertical, filas, columnas, (origen, destino))

    np.testing.assert_array_equal(orden, esperado)


@pytest.mark.parametrize("d", [0, 1, 3, 5])
def test_reconstruccion_respeta_ancla_y_formato(d):
    filas, columnas = 4, 5
    original = np.full((filas * (64 + d), columnas * (64 + d), 3), 120, dtype=np.uint8)
    caso = randomizador.generar_caso(original, filas, columnas, d, 17)
    ancla = ((4, 5), (2, 3))

    resultado = ensamblador.reconstruir(caso["mosaico"], filas, columnas, ancla)

    assert resultado["interleave_estimado"] == d
    assert resultado["imagen"].shape == original.shape
    assert resultado["matriz_estimada"][1, 2] == 19
    np.testing.assert_array_equal(np.sort(resultado["matriz_estimada"].ravel()), np.arange(filas * columnas))


def test_franjas_negras_no_reducen_parches_bajo_el_minimo():
    mosaico = np.zeros((256, 256, 3), dtype=np.uint8)
    resultado = ensamblador.reconstruir(mosaico, 4, 4, ((1, 1), (1, 1)))
    assert resultado["interleave_estimado"] == 0


def test_refinamiento_equivale_a_recalcular_todas_las_uniones():
    rng = np.random.default_rng(7)
    original = rng.permutation(20).reshape(4, 5)
    anterior = original.copy()
    horizontal, vertical = rng.integers(1, 100, size=(2, 20, 20)).astype(float)
    ancla = (1, 2)
    celdas = [celda for celda in np.ndindex(original.shape) if celda != ancla]
    esperado = anterior.copy()
    costo = ensamblador.costo_total(esperado, horizontal, vertical)
    intercambios = 0
    for a, b in combinations(celdas, 2):
        candidato = esperado.copy()
        candidato[a], candidato[b] = candidato[b], candidato[a]
        costo_candidato = ensamblador.costo_total(candidato, horizontal, vertical)
        if costo_candidato < costo:
            esperado, costo = candidato, costo_candidato
            intercambios += 1

    refinado, aceptados = ensamblador.refinar_orden(original, horizontal, vertical, ancla)

    assert aceptados == intercambios > 0
    assert refinado[ancla] == anterior[ancla]
    np.testing.assert_array_equal(original, anterior)
    np.testing.assert_array_equal(refinado, esperado)
