"""Pruebas del layout propio: posiciones, componentes, aislamiento y datasets."""

import math
from pathlib import Path

import pytest

from core import cargador
from core.grafo import Grafo
from core.layout import calcular_posiciones

RAIZ = Path(__file__).resolve().parent.parent
DATASETS = ("base", "aislado", "desconexo", "ciclos")


def _cargar(nombre):
    return cargador.cargar_carpeta(str(RAIZ / "data" / nombre))


def _grafo(nodos, aristas=()):
    g = Grafo()
    for nodo in nodos:
        g.agregar_nodo(nodo, nodo, "centro")
    for u, v in aristas:
        g.agregar_arista(u, v, 1.0, 10, True)
    return g


def _distancia_minima(posiciones):
    puntos = list(posiciones.values())
    minimo = math.inf
    for i in range(len(puntos)):
        for j in range(i + 1, len(puntos)):
            minimo = min(
                minimo,
                math.hypot(puntos[i][0] - puntos[j][0], puntos[i][1] - puntos[j][1]),
            )
    return minimo


def test_todos_los_nodos_tienen_posicion():
    g = _grafo(["A", "B", "C"], [("A", "B"), ("B", "C")])
    posiciones = calcular_posiciones(g)
    assert set(posiciones) == set(g.nodos())
    assert all(isinstance(x, float) and isinstance(y, float) for x, y in posiciones.values())


def test_resultado_determinista_con_la_misma_semilla():
    g = _cargar("base")
    assert calcular_posiciones(g, semilla=42) == calcular_posiciones(g, semilla=42)
    assert calcular_posiciones(g, semilla=7) == calcular_posiciones(g, semilla=7)


def test_dentro_del_area():
    g = _cargar("base")
    ancho, alto = 800, 500
    posiciones = calcular_posiciones(g, ancho=ancho, alto=alto)
    for x, y in posiciones.values():
        assert 0.0 <= x <= ancho
        assert 0.0 <= y <= alto


def test_grafo_vacio_devuelve_diccionario_vacio():
    assert calcular_posiciones(Grafo()) == {}


def test_componentes_quedan_separadas():
    g = _grafo(
        ["A1", "A2", "B1", "B2", "C1", "C2"],
        [("A1", "A2"), ("B1", "B2"), ("C1", "C2")],
    )
    pos = calcular_posiciones(g)
    cajas = []
    for comp in (["A1", "A2"], ["B1", "B2"], ["C1", "C2"]):
        xs = [pos[n][0] for n in comp]
        ys = [pos[n][1] for n in comp]
        cajas.append((min(xs), min(ys), max(xs), max(ys)))
    for i in range(len(cajas)):
        for j in range(i + 1, len(cajas)):
            a, b = cajas[i], cajas[j]
            separadas = (
                a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]
            )
            assert separadas


def test_nodos_aislados_van_en_fila_aparte():
    g = _grafo(
        ["A", "B", "X", "Y"],
        [("A", "B")],
    )
    pos = calcular_posiciones(g)
    assert pos["X"][1] == pytest.approx(pos["Y"][1])
    assert pos["X"][1] > max(pos["A"][1], pos["B"][1])
    assert pos["X"][0] != pytest.approx(pos["Y"][0])


def test_usa_coordenadas_existentes_escaladas_al_area():
    g = Grafo()
    for nodo, x, y in (("A", 0, 0), ("B", 10, 0), ("C", 0, 5)):
        g.agregar_nodo(nodo, nodo, "centro", x, y)
    pos = calcular_posiciones(g, ancho=500, alto=300)
    assert set(pos) == {"A", "B", "C"}
    assert pos["A"][0] < pos["B"][0]
    assert pos["A"][1] < pos["C"][1]
    for x, y in pos.values():
        assert 0.0 <= x <= 500
        assert 0.0 <= y <= 300


@pytest.mark.parametrize("nombre", DATASETS)
def test_datasets_tienen_posiciones_validas_y_separadas(nombre):
    g = _cargar(nombre)
    ancho, alto = 1000, 700
    pos = calcular_posiciones(g, ancho=ancho, alto=alto)
    assert set(pos) == set(g.nodos())
    for x, y in pos.values():
        assert 0.0 <= x <= ancho
        assert 0.0 <= y <= alto
    if len(pos) > 1:
        assert _distancia_minima(pos) >= 60.0


def test_calcular_posiciones_no_modifica_el_grafo():
    g = _cargar("base")
    info_antes = {n: g.info_nodo(n) for n in g.nodos()}
    aristas_antes = g.aristas()
    nodos_antes = g.nodos()

    calcular_posiciones(g)

    assert g.nodos() == nodos_antes
    assert g.aristas() == aristas_antes
    assert {n: g.info_nodo(n) for n in g.nodos()} == info_antes


def test_mas_de_300_nodos_usa_layout_rapido_sin_fallar():
    g = Grafo()
    for i in range(305):
        tipo = ("bodega", "centro", "punto_entrega")[i % 3]
        g.agregar_nodo(f"N{i}", f"Nodo {i}", tipo)
    for i in range(304):
        g.agregar_arista(f"N{i}", f"N{i + 1}", 1.0, 10, True)
    pos = calcular_posiciones(g, ancho=1000, alto=700)
    assert len(pos) == 305
    assert all(0.0 <= x <= 1000 and 0.0 <= y <= 700 for x, y in pos.values())
    assert pos == calcular_posiciones(g, ancho=1000, alto=700)
