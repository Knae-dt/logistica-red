"""Fotos completas paso a paso de BFS y DFS para animar los recorridos.

Cada paso corresponde, en el mismo orden, a una fila de traza_bfs o traza_dfs.
No se parsean textos: se replican los recorridos usando solo la API del grafo.
"""

from collections import deque

from core.errores import NodoInexistenteError


def _vecinos_activos(grafo, nodo):
    return sorted(dest for dest, _, _, _ in grafo.vecinos(nodo, solo_activas=True))


def _exigir_nodo(grafo, nodo):
    if not grafo.existe_nodo(nodo):
        raise NodoInexistenteError(f"El nodo '{nodo}' no existe en el grafo")


def _reconstruir_ruta(padres, origen, destino):
    if destino is None or destino not in padres:
        return []
    camino = []
    actual = destino
    while actual is not None:
        camino.append(actual)
        actual = padres.get(actual)
    camino.reverse()
    return camino if camino and camino[0] == origen else []


def pasos_bfs(grafo, origen, destino=None):
    """Lista de pasos BFS con colores, nivel, árbol acumulado y ruta final."""
    _exigir_nodo(grafo, origen)
    if destino is not None:
        _exigir_nodo(grafo, destino)

    color = {n: "blanco" for n in grafo.nodos()}
    nivel = {}
    padres = {}
    aristas_arbol = []
    pasos = []

    color[origen] = "gris"
    nivel[origen] = 0
    padres[origen] = None
    cola = deque([origen])
    pasos.append(
        {
            "color": dict(color),
            "actual": origen,
            "aristas_arbol": list(aristas_arbol),
            "nivel": dict(nivel),
            "descripcion": f"Descubre {origen}, nivel 0",
            "descubiertos": [origen],
            "finalizados": [],
        }
    )

    while cola:
        actual = cola.popleft()
        dist_actual = nivel[actual]
        descubiertos = []
        for vecino in _vecinos_activos(grafo, actual):
            if color[vecino] == "blanco":
                color[vecino] = "gris"
                nivel[vecino] = dist_actual + 1
                padres[vecino] = actual
                aristas_arbol.append((actual, vecino))
                cola.append(vecino)
                descubiertos.append(vecino)

        color[actual] = "negro"
        if descubiertos:
            descripcion = (
                f"Procesa {actual}: descubre {', '.join(descubiertos)}"
            )
        else:
            descripcion = f"Procesa {actual}: sin nuevos vecinos"
        pasos.append(
            {
                "color": dict(color),
                "actual": actual,
                "aristas_arbol": list(aristas_arbol),
                "nivel": dict(nivel),
                "descripcion": descripcion,
                "descubiertos": descubiertos,
                "finalizados": [actual],
            }
        )

    pasos[-1]["ruta"] = _reconstruir_ruta(padres, origen, destino)
    return pasos


def pasos_dfs(grafo, origen):
    """Lista de pasos DFS con colores, tiempos (d, f) y árbol acumulado."""
    _exigir_nodo(grafo, origen)

    color = {n: "blanco" for n in grafo.nodos()}
    tiempos = {}
    pila = []
    siguiente = {}
    lista_vec = {}
    aristas_arbol = []
    pasos = []
    reloj = 0

    def foto_tiempos():
        return {nodo: (datos[1], datos[2]) for nodo, datos in tiempos.items()}

    def descubrir(nodo, padre):
        nonlocal reloj
        reloj += 1
        tiempos[nodo] = [padre, reloj, None]
        color[nodo] = "gris"
        pila.append(nodo)
        lista_vec[nodo] = _vecinos_activos(grafo, nodo)
        siguiente[nodo] = 0
        if padre is not None:
            aristas_arbol.append((padre, nodo))
        pasos.append(
            {
                "color": dict(color),
                "actual": nodo,
                "aristas_arbol": list(aristas_arbol),
                "tiempos": foto_tiempos(),
                "descripcion": f"Descubre {nodo}: d={reloj}",
                "descubiertos": [nodo],
                "finalizados": [],
            }
        )

    descubrir(origen, None)
    while pila:
        actual = pila[-1]
        vecinos = lista_vec[actual]
        i = siguiente[actual]
        while i < len(vecinos) and vecinos[i] in tiempos:
            i += 1
        if i < len(vecinos):
            siguiente[actual] = i + 1
            descubrir(vecinos[i], actual)
        else:
            reloj += 1
            tiempos[actual][2] = reloj
            color[actual] = "negro"
            pila.pop()
            pasos.append(
                {
                    "color": dict(color),
                    "actual": actual,
                    "aristas_arbol": list(aristas_arbol),
                    "tiempos": foto_tiempos(),
                    "descripcion": f"Finaliza {actual}: f={reloj}",
                    "descubiertos": [],
                    "finalizados": [actual],
                }
            )

    return pasos
