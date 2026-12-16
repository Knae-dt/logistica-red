"""Árbol de expansión mínimo (Kruskal y Prim) sobre la red tratada como no dirigida.

Solo se usan aristas activas. Una calle de doble sentido (u->v y v->u) se
colapsa en una sola arista {u,v} con el menor costo. Los resultados son
deterministas: desempates por (peso, u, v).
Complejidad: Kruskal O(E log E) tiempo y O(V+E) espacio; Prim con heap
O(E log V) tiempo y O(V+E) espacio. Las trazas son didácticas y más costosas.
"""

import heapq

from core.errores import ErrorGrafo, NodoInexistenteError


def _aristas_no_dirigidas(grafo, nodos=None):
    """Aristas activas {u, v} con u < v y el menor costo entre ambos sentidos."""
    permitidos = None if nodos is None else set(nodos)
    por_par = {}
    for origen, destino, costo, _, _ in grafo.aristas(solo_activas=True):
        if permitidos is not None and (
            origen not in permitidos or destino not in permitidos
        ):
            continue
        u, v = (origen, destino) if origen < destino else (destino, origen)
        actual = por_par.get((u, v))
        if actual is None or costo < actual:
            por_par[(u, v)] = costo
    aristas = [(u, v, peso) for (u, v), peso in por_par.items()]
    aristas.sort(key=lambda a: (a[2], a[0], a[1]))
    return aristas


class ConjuntosDisjuntos:
    """Union-Find con compresión de caminos y unión por rango."""

    def __init__(self, elementos=()):
        self._padre = {x: x for x in elementos}
        self._rango = {x: 0 for x in elementos}

    def _agregar(self, x):
        if x not in self._padre:
            self._padre[x] = x
            self._rango[x] = 0

    def encontrar(self, x):
        self._agregar(x)
        raiz = x
        while self._padre[raiz] != raiz:
            raiz = self._padre[raiz]
        # Segunda pasada: comprime todos los nodos del camino hacia la raíz
        while self._padre[x] != x:
            siguiente = self._padre[x]
            self._padre[x] = raiz
            x = siguiente
        return raiz

    def unir(self, a, b):
        ra, rb = self.encontrar(a), self.encontrar(b)
        if ra == rb:
            return False
        if self._rango[ra] < self._rango[rb]:
            ra, rb = rb, ra
        self._padre[rb] = ra
        if self._rango[ra] == self._rango[rb]:
            self._rango[ra] += 1
        return True


def _universo(grafo, nodos):
    return set(grafo.nodos()) if nodos is None else set(nodos)


def kruskal_detalle(grafo, nodos=None):
    """Devuelve aristas elegidas, rechazadas, costo, componentes y aislados."""
    universo = _universo(grafo, nodos)
    conjuntos = ConjuntosDisjuntos(universo)
    elegidas = []
    rechazadas = []
    costo = 0.0
    incidentes = set()

    for u, v, peso in _aristas_no_dirigidas(grafo, nodos):
        incidentes.add(u)
        incidentes.add(v)
        if conjuntos.unir(u, v):
            elegidas.append((u, v, peso))
            costo += peso
        else:
            rechazadas.append((u, v, peso))

    aislados = sorted(n for n in universo if n not in incidentes)
    componentes = len({conjuntos.encontrar(n) for n in universo}) if universo else 0
    return {
        "aristas": elegidas,
        "rechazadas": rechazadas,
        "costo": costo,
        "componentes": componentes,
        "nodos_aislados": aislados,
    }


def kruskal(grafo, nodos=None):
    """Bosque de expansión mínimo: (aristas, costo_total)."""
    detalle = kruskal_detalle(grafo, nodos)
    return detalle["aristas"], detalle["costo"]


def traza_kruskal(grafo, nodos=None):
    """Filas (paso, "u-v", peso) solo para aristas elegidas, más la fila Total."""
    detalle = kruskal_detalle(grafo, nodos)
    filas = []
    for paso, (u, v, peso) in enumerate(detalle["aristas"], start=1):
        filas.append((paso, f"{u}-{v}", peso))
    filas.append(("Total", "", detalle["costo"]))
    return filas


def _validar_origen(grafo, origen, nodos):
    """Devuelve False solo para grafo vacío; valida existencia y subconjunto."""
    if grafo.num_nodos() == 0:
        return False
    if not grafo.existe_nodo(origen):
        raise NodoInexistenteError(f"El nodo {origen} no existe en el grafo")
    if nodos is not None and origen not in set(nodos):
        raise ErrorGrafo(f"El nodo {origen} no pertenece a los nodos considerados")
    return True


def _adyacencia(grafo, nodos=None):
    ady = {}
    for u, v, peso in _aristas_no_dirigidas(grafo, nodos):
        ady.setdefault(u, []).append((v, peso))
        ady.setdefault(v, []).append((u, peso))
    return ady


def prim(grafo, origen, nodos=None):
    """MST de la componente del origen con heap: (aristas, costo)."""
    if not _validar_origen(grafo, origen, nodos):
        return [], 0.0

    ady = _adyacencia(grafo, nodos)
    en_arbol = {origen}
    heap = []
    for vecino, peso in ady.get(origen, []):
        heapq.heappush(heap, (peso, origen, vecino))

    aristas = []
    costo = 0.0
    while heap:
        peso, u, v = heapq.heappop(heap)
        if v in en_arbol:
            continue
        en_arbol.add(v)
        aristas.append((u, v, peso))
        costo += peso
        for vecino, peso_nuevo in ady.get(v, []):
            if vecino not in en_arbol:
                heapq.heappush(heap, (peso_nuevo, v, vecino))
    return aristas, costo


def _formatear_numero(valor):
    # Máximo 2 decimales, sin ceros sobrantes
    texto = f"{valor:.2f}".rstrip("0").rstrip(".")
    return "0" if texto in ("", "-0") else texto


def _texto_total(pesos, total):
    if not pesos:
        return f"Σ = {_formatear_numero(total)}"
    suma = " + ".join(_formatear_numero(p) for p in pesos)
    return f"Σ = {suma} = {_formatear_numero(total)}"


def traza_prim(grafo, origen, nodos=None):
    """Traza didáctica de Prim como lista de dicts (un dict por paso y Total)."""
    if grafo.num_nodos() == 0:
        return []
    _validar_origen(grafo, origen, nodos)

    universo = _universo(grafo, nodos)
    ady = _adyacencia(grafo, nodos)
    en_arbol = set()

    # Cada entrada es [u, v, peso, estado]: "" normal, "anotada" o "marcada"
    pendientes = []
    filas = []
    pesos = []
    total = 0.0
    entra = origen
    paso = 1

    while True:
        # Ciclo de vida: las "marcada" del paso anterior se eliminan; las
        # "anotada" pasan a mostrarse marcadas en este paso.
        pendientes = [e for e in pendientes if e[3] != "marcada"]
        for e in pendientes:
            if e[3] == "anotada":
                e[3] = "marcada"

        # El vértice entra al árbol y aporta aristas hacia nodos fuera del árbol
        en_arbol.add(entra)
        previas = [(u, v, peso) for u, v, peso, _ in pendientes]
        nuevas = []
        for vecino, peso in ady.get(entra, []):
            if vecino not in en_arbol:
                nuevas.append((peso, entra, vecino))
        nuevas.sort()
        nuevas_entradas = []
        for peso, u, v in nuevas:
            entrada = [u, v, peso, ""]
            pendientes.append(entrada)
            nuevas_entradas.append(entrada)

        # Columna Vértice: primero las nuevas y después las pendientes previas
        candidatas = [
            (u, v, peso) for u, v, peso, _ in nuevas_entradas
        ] + previas
        marcadas = [
            (u, v, peso) for u, v, peso, estado in pendientes if estado == "marcada"
        ]

        elegibles = [e for e in pendientes if e[3] == ""]
        if not elegibles:
            sin_alcanzar = sorted(n for n in universo if n not in en_arbol)
            if sin_alcanzar:
                nota = (
                    "Sin más candidatas; no alcanzados: "
                    + ", ".join(sin_alcanzar)
                )
            else:
                nota = "— árbol completo"
            filas.append(
                {
                    "paso": paso,
                    "vertice": entra,
                    "candidatas": candidatas,
                    "marcadas": marcadas,
                    "arista": None,
                    "ciclos": [],
                    "nota": nota,
                    "total": None,
                }
            )
            break

        elegida = min(elegibles, key=lambda e: (e[2], e[0], e[1]))
        indice = next(i for i, e in enumerate(pendientes) if e is elegida)
        pendientes.pop(indice)
        arista = (elegida[0], elegida[1], elegida[2])
        pesos.append(elegida[2])
        total += elegida[2]

        # El vértice nuevo ya cuenta como parte del árbol para detectar ciclos
        en_arbol.add(elegida[1])

        ciclos = []
        for e in pendientes:
            if e[3] == "" and e[0] in en_arbol and e[1] in en_arbol:
                e[3] = "anotada"
                ciclos.append((e[0], e[1], e[2]))

        filas.append(
            {
                "paso": paso,
                "vertice": entra,
                "candidatas": candidatas,
                "marcadas": marcadas,
                "arista": arista,
                "ciclos": ciclos,
                "nota": "",
                "total": None,
            }
        )
        entra = arista[1]
        paso += 1

    filas.append(
        {
            "paso": "Total",
            "vertice": "",
            "candidatas": [],
            "marcadas": [],
            "arista": None,
            "ciclos": [],
            "nota": _texto_total(pesos, total),
            "total": total,
        }
    )
    return filas
