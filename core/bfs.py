from collections import deque
from core.errores import NodoInexistenteError


def bfs(grafo, origen):
    # Calcula padre y nivel de cada nodo alcanzable desde el origen
    if not grafo.existe_nodo(origen):
        raise NodoInexistenteError(f"El nodo {origen} no existe en el grafo")

    visitados = {origen: (None, 0)}
    cola = deque([origen])

    while cola:
        actual = cola.popleft()
        _, nivel_actual = visitados[actual]
        vecinos = sorted(
            dest for dest, _, _, _ in grafo.vecinos(actual, solo_activas=True)
        )
        for vecino in vecinos:
            if vecino not in visitados:
                visitados[vecino] = (actual, nivel_actual + 1)
                cola.append(vecino)

    return visitados


def ruta_bfs(resultado, origen, destino):
    # Reconstruye el camino con menos saltos desde el origen al destino
    if destino not in resultado:
        return []

    camino = []
    actual = destino
    while actual is not None:
        camino.append(actual)
        actual = resultado[actual][0]

    camino.reverse()
    if not camino or camino[0] != origen:
        return []
    return camino


def traza_bfs(grafo, origen):
    # Construye la traza paso a paso del recorrido por anchura
    if not grafo.existe_nodo(origen):
        raise NodoInexistenteError(f"El nodo {origen} no existe en el grafo")

    visitados = {origen: (None, 0)}
    cola = deque([origen])
    pasos = []

    # Registra el descubrimiento inicial del nodo origen con distancia cero
    pasos.append(
        (
            1,
            "null",
            f"Descubre {origen}, d=0",
            f"[{origen}]",
        )
    )

    numero_paso = 2
    while cola:
        sale = cola.popleft()
        _, dist_actual = visitados[sale]

        # Ordena vecinos activos de izquierda a derecha para mantener consistencia
        vecinos = sorted(
            dest for dest, _, _, _ in grafo.vecinos(sale, solo_activas=True)
        )

        descubiertos = []
        for vecino in vecinos:
            if vecino not in visitados:
                nueva_dist = dist_actual + 1
                visitados[vecino] = (sale, nueva_dist)
                cola.append(vecino)
                descubiertos.append((vecino, nueva_dist))

        if descubiertos:
            nodos_desc = "-".join(nodo for nodo, _ in descubiertos)
            dists_desc = ", ".join(f"d={dist}" for _, dist in descubiertos)
            accion = f"Descubre {nodos_desc} - {dists_desc}"
        else:
            accion = f"Descubre null, d={dist_actual}"

        cola_texto = f"[{', '.join(cola)}]" if cola else "vacia"
        pasos.append((numero_paso, sale, accion, cola_texto))
        numero_paso += 1

    return pasos