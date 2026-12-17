"""Pruebas del MST: Kruskal, Prim, trazas y casos borde."""

from pathlib import Path

import pytest

from core import cargador
from core.errores import ErrorGrafo, NodoInexistenteError
from core.grafo import Grafo
from core.mst import (
    ConjuntosDisjuntos,
    _aristas_no_dirigidas,
    kruskal,
    kruskal_detalle,
    prim,
    traza_kruskal,
    traza_prim,
)
from services.red_service import RedService

RAIZ = Path(__file__).resolve().parent.parent


def _cargar(nombre):
    return cargador.cargar_carpeta(str(RAIZ / "data" / nombre))


def _servicio(nombre):
    servicio = RedService()
    servicio.cargar_carpeta(str(RAIZ / "data" / nombre))
    return servicio


def _grafo(nodos, aristas):
    """Construye un Grafo de prueba; aristas = (u, v, peso[, activa])."""
    g = Grafo()
    for n in nodos:
        g.agregar_nodo(n, n, "nodo")
    for arista in aristas:
        if len(arista) == 3:
            u, v, peso = arista
            activa = True
        else:
            u, v, peso, activa = arista
        g.agregar_arista(u, v, peso, 1, activa)
    return g


def _troncal(grafo):
    return {
        n
        for n in grafo.nodos()
        if grafo.info_nodo(n)["tipo"] in ("bodega", "centro")
    }


def _normalizar(aristas):
    return sorted((min(u, v), max(u, v), peso) for u, v, peso in aristas)


# ---------- Costos y Kruskal ----------
def test_kruskal_base_todos_nodos():
    g = _cargar("base")
    aristas, costo = kruskal(g)
    assert costo == pytest.approx(61.3)
    assert aristas == [
        ("C01", "P01", 6.2),
        ("C02", "P02", 7.5),
        ("C01", "P02", 9.8),
        ("C02", "P03", 11.3),
        ("B01", "C01", 12.5),
        ("B02", "C02", 14.0),
    ]


def test_kruskal_base_red_troncal():
    g = _cargar("base")
    aristas, costo = kruskal(g, _troncal(g))
    assert costo == pytest.approx(44.5)
    assert aristas == [
        ("B01", "C01", 12.5),
        ("B02", "C02", 14.0),
        ("B01", "C02", 18.0),
    ]


def test_prim_base_costos():
    g = _cargar("base")
    aristas, costo = prim(g, "B01")
    assert costo == pytest.approx(61.3)
    _, costo_troncal = prim(g, "B01", _troncal(g))
    assert costo_troncal == pytest.approx(44.5)


def test_doble_sentido_deduplicado_usa_menor_costo():
    g = _grafo(
        ["A", "B"],
        [("A", "B", 10.0), ("B", "A", 3.0)],
    )
    aristas = _aristas_no_dirigidas(g)
    assert aristas == [("A", "B", 3.0)]
    assert kruskal(g) == ([("A", "B", 3.0)], 3.0)
    assert prim(g, "A") == ([("A", "B", 3.0)], 3.0)


def test_empates_deterministas_por_peso_u_v():
    # Insertadas en desorden y con un sentido extra; el orden debe ser (peso, u, v)
    g = _grafo(
        ["D", "C", "B", "A"],
        [
            ("C", "D", 1.0),
            ("B", "D", 1.0),
            ("A", "C", 1.0),
            ("A", "B", 1.0),
            ("B", "A", 1.0),
        ],
    )
    assert _aristas_no_dirigidas(g) == [
        ("A", "B", 1.0),
        ("A", "C", 1.0),
        ("B", "D", 1.0),
        ("C", "D", 1.0),
    ]
    aristas, costo = kruskal(g)
    assert costo == pytest.approx(3.0)
    assert aristas == [
        ("A", "B", 1.0),
        ("A", "C", 1.0),
        ("B", "D", 1.0),
    ]
    aristas_prim, costo_prim = prim(g, "A")
    assert costo_prim == pytest.approx(3.0)
    assert aristas_prim == aristas


def test_aristas_inactivas_ignoradas():
    g = _grafo(
        ["A", "B", "C"],
        [
            ("A", "B", 2.0),
            ("A", "C", 1.0, False),
            ("B", "C", 3.0),
        ],
    )
    aristas, costo = kruskal(g)
    assert aristas == [("A", "B", 2.0), ("B", "C", 3.0)]
    assert costo == pytest.approx(5.0)
    aristas_prim, costo_prim = prim(g, "A")
    assert set(_normalizar(aristas_prim)) == set(_normalizar(aristas))
    assert costo_prim == pytest.approx(5.0)


def test_nodo_aislado():
    g = _grafo(["A", "B", "C"], [("A", "B", 4.0)])
    detalle = kruskal_detalle(g)
    assert detalle["aristas"] == [("A", "B", 4.0)]
    assert detalle["costo"] == pytest.approx(4.0)
    assert detalle["componentes"] == 2
    assert detalle["nodos_aislados"] == ["C"]


def test_red_desconexa_devuelve_bosque():
    g = _cargar("desconexo")
    detalle = kruskal_detalle(g)
    assert len(detalle["aristas"]) == 6
    assert detalle["componentes"] == 2
    assert detalle["costo"] == pytest.approx(62.5)
    assert detalle["nodos_aislados"] == []

    aristas_prim, costo_prim = prim(g, "B01")
    assert len(aristas_prim) == 3
    assert costo_prim == pytest.approx(28.5)
    alcanzados = {u for u, v, _ in aristas_prim} | {v for u, v, _ in aristas_prim}
    assert alcanzados == {"B01", "C01", "P01", "P02"}


def test_un_solo_nodo():
    g = _grafo(["A"], [])
    assert kruskal(g) == ([], 0.0)
    assert prim(g, "A") == ([], 0.0)
    detalle = kruskal_detalle(g)
    assert detalle["componentes"] == 1
    assert detalle["nodos_aislados"] == ["A"]
    filas = traza_prim(g, "A")
    assert len(filas) == 2
    assert filas[0]["nota"] == "— árbol completo"
    assert filas[-1]["paso"] == "Total"
    assert filas[-1]["total"] == pytest.approx(0.0)


def test_grafo_vacio():
    g = Grafo()
    assert kruskal(g) == ([], 0.0)
    assert prim(g, "A") == ([], 0.0)
    detalle = kruskal_detalle(g)
    assert detalle["componentes"] == 0
    assert detalle["nodos_aislados"] == []
    assert traza_kruskal(g) == [("Total", "", 0.0)]
    assert traza_prim(g, "A") == []


def test_origen_inexistente():
    g = _grafo(["A", "B"], [("A", "B", 1.0)])
    with pytest.raises(NodoInexistenteError):
        prim(g, "Z")
    with pytest.raises(NodoInexistenteError):
        traza_prim(g, "Z")


def test_origen_fuera_de_nodos():
    g = _grafo(["A", "B"], [("A", "B", 1.0)])
    with pytest.raises(ErrorGrafo):
        prim(g, "A", {"B"})
    with pytest.raises(ErrorGrafo):
        traza_prim(g, "A", {"B"})


def test_kruskal_igual_a_prim_en_redes_conexas():
    for nombre in ("base", "ciclos"):
        g = _cargar(nombre)
        aristas_k, costo_k = kruskal(g)
        aristas_p, costo_p = prim(g, g.nodos()[0])
        assert costo_k == pytest.approx(costo_p, abs=1e-9)
        assert _normalizar(aristas_k) == _normalizar(aristas_p)

    g = _cargar("base")
    troncal = _troncal(g)
    _, costo_k = kruskal(g, troncal)
    _, costo_p = prim(g, "B01", troncal)
    assert costo_k == pytest.approx(costo_p, abs=1e-9)


def test_union_find_comprime_y_une_por_rango():
    uf = ConjuntosDisjuntos(["A", "B", "C"])
    assert uf.unir("A", "B") is True
    assert uf.unir("B", "A") is False
    assert uf.encontrar("A") == uf.encontrar("B")
    assert uf.unir("B", "C") is True
    assert uf.encontrar("C") == uf.encontrar("A")
    assert uf.unir("A", "C") is False


# ---------- Trazas de Kruskal ----------
def test_traza_kruskal_solo_elegidas_y_total():
    g = _cargar("base")
    filas = traza_kruskal(g)
    assert filas[:-1] == [
        (1, "C01-P01", 6.2),
        (2, "C02-P02", 7.5),
        (3, "C01-P02", 9.8),
        (4, "C02-P03", 11.3),
        (5, "B01-C01", 12.5),
        (6, "B02-C02", 14.0),
    ]
    assert filas[-1][0] == "Total"
    assert filas[-1][1] == ""
    assert filas[-1][2] == pytest.approx(61.3)
    assert all(fila[1] != "B01-C02" for fila in filas)


# ---------- Trazas de Prim ----------
def _esperado(paso, vertice, candidatas, arista, ciclos=(), marcadas=()):
    return {
        "paso": paso,
        "vertice": vertice,
        "candidatas": list(candidatas),
        "marcadas": list(marcadas),
        "arista": arista,
        "ciclos": list(ciclos),
    }


def test_traza_prim_base_secuencia_completa():
    g = _cargar("base")
    filas = traza_prim(g, "B01")
    assert len(filas) == 8

    b01_c02 = ("B01", "C02", 18.0)
    esperados = [
        _esperado(
            1,
            "B01",
            [("B01", "C01", 12.5), b01_c02],
            ("B01", "C01", 12.5),
        ),
        _esperado(
            2,
            "C01",
            [("C01", "P01", 6.2), ("C01", "P02", 9.8), b01_c02],
            ("C01", "P01", 6.2),
        ),
        _esperado(
            3,
            "P01",
            [b01_c02, ("C01", "P02", 9.8)],
            ("C01", "P02", 9.8),
        ),
        _esperado(
            4,
            "P02",
            [("P02", "C02", 7.5), b01_c02],
            ("P02", "C02", 7.5),
            ciclos=[b01_c02],
        ),
        _esperado(
            5,
            "C02",
            [("C02", "P03", 11.3), ("C02", "B02", 14.0), b01_c02],
            ("C02", "P03", 11.3),
            marcadas=[b01_c02],
        ),
        _esperado(
            6,
            "P03",
            [("C02", "B02", 14.0)],
            ("C02", "B02", 14.0),
        ),
        _esperado(7, "B02", [], None),
    ]

    for fila, esperado in zip(filas[:-1], esperados):
        for clave, valor in esperado.items():
            assert fila[clave] == valor, (fila["paso"], clave, fila[clave], valor)
        assert fila["nota"] == ("— árbol completo" if fila["paso"] == 7 else "")
        assert fila["total"] is None

    total = filas[-1]
    assert total["paso"] == "Total"
    assert total["vertice"] == ""
    assert total["arista"] is None
    assert total["total"] == pytest.approx(61.3)
    assert total["nota"] == "Σ = 12.5 + 6.2 + 9.8 + 7.5 + 11.3 + 14 = 61.3"


def test_traza_prim_anotar_marcar_eliminar_y_total():
    g = _cargar("base")
    filas = traza_prim(g, "B01")
    arista_ciclo = ("B01", "C02", 18.0)

    paso4 = filas[3]
    assert arista_ciclo in paso4["ciclos"]
    assert arista_ciclo in paso4["candidatas"]
    assert arista_ciclo not in paso4["marcadas"]

    paso5 = filas[4]
    assert arista_ciclo in paso5["marcadas"]
    assert arista_ciclo in paso5["candidatas"]
    assert arista_ciclo not in paso5["ciclos"]

    paso6 = filas[5]
    assert arista_ciclo not in paso6["candidatas"]
    assert arista_ciclo not in paso6["marcadas"]
    assert arista_ciclo not in paso6["ciclos"]

    assert filas[-1]["paso"] == "Total"
    assert filas[-1]["total"] == pytest.approx(61.3)


def test_traza_prim_red_desconexa_nota_no_alcanzados():
    g = _cargar("desconexo")
    filas = traza_prim(g, "B01")
    assert filas[-2]["vertice"] == "P02"
    assert filas[-2]["arista"] is None
    assert filas[-2]["nota"] == (
        "Sin más candidatas; no alcanzados: B02, C02, P03, P04"
    )
    assert filas[-1]["paso"] == "Total"
    assert filas[-1]["total"] == pytest.approx(28.5)
    assert filas[-1]["nota"] == "Σ = 12.5 + 6.2 + 9.8 = 28.5"


def test_traza_prim_respeta_nodos_del_subconjunto():
    g = _cargar("base")
    filas = traza_prim(g, "B01", _troncal(g))
    assert filas[-1]["total"] == pytest.approx(44.5)
    assert filas[-1]["nota"] == "Σ = 12.5 + 18 + 14 = 44.5"
    vertices = [f["vertice"] for f in filas[:-1]]
    assert vertices == ["B01", "C01", "C02", "B02"]
    elegidas = [f["arista"] for f in filas[:-1]]
    assert elegidas == [
        ("B01", "C01", 12.5),
        ("B01", "C02", 18.0),
        ("C02", "B02", 14.0),
        None,
    ]


# ---------- Servicio ----------
def _servicio_csv_no_dirigido():
    servicio = RedService()
    servicio.cargar_csv(
        str(RAIZ / "data" / "base" / "nodos.csv"),
        str(RAIZ / "data" / "base" / "aristas_no_dirigida.csv"),
    )
    return servicio


def test_servicio_es_dirigida_aristas_y_archivo_no_dirigido():
    assert _servicio("base").es_dirigida() is True
    assert _servicio_csv_no_dirigido().es_dirigida() is False


def test_servicio_mst_con_archivo_no_dirigido():
    servicio = _servicio_csv_no_dirigido()

    completa = servicio.mst(solo_troncal=False)
    assert completa["costo_total"] == pytest.approx(61.3)
    assert completa["componentes"] == 1
    assert len(completa["nodos_considerados"]) == 7
    assert completa["coinciden"] is True

    troncal = servicio.mst()
    assert troncal["costo_total"] == pytest.approx(44.5)
    assert troncal["componentes"] == 1
    assert troncal["nodos_considerados"] == ["B01", "B02", "C01", "C02"]
    assert troncal["coinciden"] is True

    prim_completa = servicio.mst("prim", solo_troncal=False)
    assert prim_completa["costo_total"] == pytest.approx(61.3)
    prim_troncal = servicio.mst("prim")
    assert prim_troncal["costo_total"] == pytest.approx(44.5)


def test_servicio_mst_base_troncal_y_completa():
    servicio = _servicio("base")

    troncal = servicio.mst()
    assert troncal["algoritmo"] == "kruskal"
    assert troncal["costo_total"] == pytest.approx(44.5)
    assert troncal["componentes"] == 1
    assert troncal["nodos_considerados"] == ["B01", "B02", "C01", "C02"]
    assert troncal["nodos_no_alcanzados"] == []
    assert troncal["coinciden"] is True
    assert len(troncal["aristas"]) == 3

    completa = servicio.mst(solo_troncal=False)
    assert completa["costo_total"] == pytest.approx(61.3)
    assert completa["componentes"] == 1
    assert len(completa["nodos_considerados"]) == 7
    assert completa["nodos_no_alcanzados"] == []
    assert completa["coinciden"] is True
    assert len(completa["aristas"]) == 6

    prim_troncal = servicio.mst("prim")
    assert prim_troncal["costo_total"] == pytest.approx(44.5)
    assert prim_troncal["coinciden"] is True
    prim_completa = servicio.mst("prim", solo_troncal=False)
    assert prim_completa["costo_total"] == pytest.approx(61.3)
    assert prim_completa["coinciden"] is True


@pytest.mark.parametrize("nombre", ["desconexo", "aislado"])
@pytest.mark.parametrize("algoritmo", ["kruskal", "prim"])
def test_servicio_mst_redes_desconexas_no_falla(nombre, algoritmo):
    servicio = _servicio(nombre)
    for solo_troncal in (True, False):
        resultado = servicio.mst(algoritmo, solo_troncal=solo_troncal)
        assert resultado["algoritmo"] == algoritmo
        assert resultado["componentes"] >= 1
        assert resultado["nodos_considerados"]
        assert isinstance(resultado["aristas"], list)
        assert isinstance(resultado["rechazadas"], list)
        if resultado["componentes"] > 1:
            assert resultado["coinciden"] is None
            assert resultado["nodos_no_alcanzados"]
        else:
            assert resultado["coinciden"] is True

        traza = servicio.traza_mst(algoritmo, solo_troncal=solo_troncal)
        assert isinstance(traza, list) and traza


def test_servicio_traza_mst_base():
    servicio = _servicio("base")
    traza_k = servicio.traza_mst("kruskal")
    assert traza_k[-1][0] == "Total"
    assert traza_k[-1][2] == pytest.approx(44.5)
    assert len(traza_k) == 4

    traza_p = servicio.traza_mst("prim", "B01", solo_troncal=False)
    assert traza_p[-1]["paso"] == "Total"
    assert traza_p[-1]["total"] == pytest.approx(61.3)
