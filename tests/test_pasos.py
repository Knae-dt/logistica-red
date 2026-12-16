"""Pruebas de las fotos paso a paso de BFS y DFS."""

from pathlib import Path

import pytest

from core import cargador
from core.bfs import bfs, ruta_bfs, traza_bfs
from core.dfs import dfs, resumen_dfs, traza_dfs
from core.errores import NodoInexistenteError
from core.pasos import pasos_bfs, pasos_dfs

RAIZ = Path(__file__).resolve().parent.parent
DATASETS = ("base", "desconexo", "aislado", "ciclos")
RANGO_COLOR = {"blanco": 0, "gris": 1, "negro": 2}


def _cargar(nombre):
    return cargador.cargar_carpeta(str(RAIZ / "data" / nombre))


def _verificar_colores(pasos, grafo, origen):
    nodos = set(grafo.nodos())
    assert pasos[0]["color"][origen] == "gris"
    assert all(
        pasos[0]["color"][n] == "blanco" for n in nodos if n != origen
    )
    for paso in pasos:
        assert set(paso["color"]) == nodos
        assert all(color in RANGO_COLOR for color in paso["color"].values())
    for anterior, siguiente in zip(pasos, pasos[1:]):
        for nodo in nodos:
            assert (
                RANGO_COLOR[anterior["color"][nodo]]
                <= RANGO_COLOR[siguiente["color"][nodo]]
            )


@pytest.mark.parametrize("nombre", DATASETS)
def test_bfs_pasos_colores_y_orden_como_traza(nombre):
    grafo = _cargar(nombre)
    origen = grafo.nodos()[0]
    destino = grafo.nodos()[-1]
    pasos = pasos_bfs(grafo, origen, destino)
    traza = traza_bfs(grafo, origen)

    assert len(pasos) == len(traza)
    _verificar_colores(pasos, grafo, origen)

    recorrido = bfs(grafo, origen)
    alcanzables = set(recorrido)
    for nodo in grafo.nodos():
        esperado = "negro" if nodo in alcanzables else "blanco"
        assert pasos[-1]["color"][nodo] == esperado

    gris_pasos = [n for paso in pasos for n in paso["descubiertos"]]
    negro_pasos = [n for paso in pasos for n in paso["finalizados"]]

    # Orden de finalizacion (negro): directamente la columna "Sale" de la traza.
    negro_traza = [fila[1] for fila in traza[1:]]
    # Orden de descubrimiento (gris): se extrae de "Accion vecinos" en la traza.
    gris_traza = []
    for _numero, _sale, accion, _cola in traza:
        if not accion.startswith("Descubre "):
            continue
        resto = accion[len("Descubre "):]
        if resto.startswith("null"):
            continue
        if " - " in resto:
            resto = resto.split(" - ", 1)[0]
        elif ", d=" in resto:
            resto = resto.split(", d=", 1)[0]
        else:
            continue
        gris_traza.extend(n for n in resto.split("-") if n and n != "null")

    assert gris_pasos == gris_traza
    assert negro_pasos == negro_traza
    assert pasos[0]["actual"] == origen
    assert [paso["actual"] for paso in pasos[1:]] == [
        fila[1] for fila in traza[1:]
    ]

    arbol_final = pasos[-1]["aristas_arbol"]
    assert len(arbol_final) == len(alcanzables) - 1
    for anterior, siguiente in zip(pasos, pasos[1:]):
        assert (
            siguiente["aristas_arbol"][: len(anterior["aristas_arbol"])]
            == anterior["aristas_arbol"]
        )

    assert pasos[-1]["ruta"] == ruta_bfs(recorrido, origen, destino)


@pytest.mark.parametrize("nombre", DATASETS)
def test_dfs_pasos_colores_y_orden_como_traza(nombre):
    grafo = _cargar(nombre)
    origen = grafo.nodos()[0]
    pasos = pasos_dfs(grafo, origen)
    traza = traza_dfs(grafo, origen)

    assert len(pasos) == len(traza)
    _verificar_colores(pasos, grafo, origen)

    alcanzables = set(dfs(grafo, origen))
    for nodo in grafo.nodos():
        esperado = "negro" if nodo in alcanzables else "blanco"
        assert pasos[-1]["color"][nodo] == esperado

    gris_pasos = [n for paso in pasos for n in paso["descubiertos"]]
    negro_pasos = [n for paso in pasos for n in paso["finalizados"]]

    # La traza indica el tiempo de cada evento y el resumen asocia tiempo->nodo.
    resumen = resumen_dfs(grafo, origen)
    descubierto_en = {fila[2]: fila[0] for fila in resumen}
    finalizado_en = {fila[3]: fila[0] for fila in resumen}
    gris_traza = []
    negro_traza = []
    for fila in traza:
        tiempo, descubrimiento, finalizacion = fila[0], fila[1], fila[2]
        if descubrimiento:
            gris_traza.append(descubierto_en[tiempo])
        elif finalizacion:
            negro_traza.append(finalizado_en[tiempo])

    assert gris_pasos == gris_traza
    assert negro_pasos == negro_traza
    for paso in pasos:
        eventos = paso["descubiertos"] + paso["finalizados"]
        assert len(eventos) == 1
        assert paso["actual"] == eventos[0]

    arbol_final = pasos[-1]["aristas_arbol"]
    assert len(arbol_final) == len(alcanzables) - 1
    for anterior, siguiente in zip(pasos, pasos[1:]):
        assert (
            siguiente["aristas_arbol"][: len(anterior["aristas_arbol"])]
            == anterior["aristas_arbol"]
        )

    tiempos_resumen = {
        nodo: (d, f) for nodo, _padre, d, f, _df in resumen
    }
    assert pasos[-1]["tiempos"] == tiempos_resumen


def test_pasos_son_copias_independientes():
    grafo = _cargar("base")
    origen = grafo.nodos()[0]
    pasos = pasos_bfs(grafo, origen)
    color_paso_2 = dict(pasos[1]["color"])
    nivel_paso_2 = dict(pasos[1]["nivel"])
    arbol_paso_2 = list(pasos[1]["aristas_arbol"])
    descubiertos_paso_2 = list(pasos[1]["descubiertos"])
    assert pasos[0]["color"][origen] == "gris"

    pasos[0]["color"][origen] = "negro"
    pasos[0]["color"]["inexistente"] = "gris"
    pasos[0]["nivel"][origen] = 99
    pasos[0]["aristas_arbol"].append(("X", "Y"))
    pasos[0]["descubiertos"].append("X")

    assert pasos[1]["color"] == color_paso_2
    assert pasos[1]["nivel"] == nivel_paso_2
    assert pasos[1]["aristas_arbol"] == arbol_paso_2
    assert pasos[1]["descubiertos"] == descubiertos_paso_2


def test_nodos_inexistentes_lanzan_error():
    grafo = _cargar("base")
    with pytest.raises(NodoInexistenteError):
        pasos_bfs(grafo, "NO_EXISTE")
    with pytest.raises(NodoInexistenteError):
        pasos_bfs(grafo, grafo.nodos()[0], "NO_EXISTE")
    with pytest.raises(NodoInexistenteError):
        pasos_dfs(grafo, "NO_EXISTE")
