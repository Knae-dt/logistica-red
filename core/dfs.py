from core.errores import NodoInexistenteError


def _vecinos_ordenados(grafo, nodo):
    # Vecinos activos de salida, en orden alfabético
    return sorted(dest for dest, _, _, _ in grafo.vecinos(nodo, solo_activas=True))


def _exigir_origen(grafo, origen):
    if not grafo.existe_nodo(origen):
        raise NodoInexistenteError(f"El nodo {origen} no existe en el grafo")


def _recorrer(grafo, origen):
    """Ejecuta el DFS y devuelve (pasos, tiempos, orden).

    pasos:   filas (t, descubrimiento, finalizado, padres, pila, vecinos) como en el cuaderno.
    tiempos: {nodo: (padre, d, f)}
    orden:   {nodo: orden_de_visita} (1 para el origen)
    """
    _exigir_origen(grafo, origen)

    tiempos = {}        # nodo -> [padre, d, f]
    orden = {}
    pasos = []
    pila = []           # nodos grises (descubiertos y aún abiertos)
    siguiente = {}      # nodo -> índice del próximo vecino por revisar
    lista_vec = {}      # nodo -> vecinos ordenados
    reloj = 0

    def descubrir(nodo, padre):
        nonlocal reloj
        reloj += 1
        tiempos[nodo] = [padre, reloj, None]
        orden[nodo] = len(orden) + 1
        pila.append(nodo)
        lista_vec[nodo] = _vecinos_ordenados(grafo, nodo)
        siguiente[nodo] = 0
        pasos.append((
            reloj,
            f"d[{nodo}]={reloj}",
            "",
            f"P[{nodo}]={padre if padre is not None else '∅'}",
            "[" + ",".join(pila) + "]",
            ", ".join(lista_vec[nodo]),
        ))

    descubrir(origen, None)
    while pila:
        actual = pila[-1]
        vecinos = lista_vec[actual]
        i = siguiente[actual]
        while i < len(vecinos) and vecinos[i] in tiempos:   # ya descubierto
            i += 1
        if i < len(vecinos):
            siguiente[actual] = i + 1
            descubrir(vecinos[i], actual)
        else:
            reloj += 1
            tiempos[actual][2] = reloj
            pila.pop()
            pasos.append((
                reloj,
                "",
                f"f[{actual}]={reloj}",
                "",
                "[" + ",".join(pila) + "]",
                "",
            ))

    return pasos, {n: tuple(v) for n, v in tiempos.items()}, orden


def dfs(grafo, origen):
    """Devuelve {nodo: orden_de_visita} de los nodos alcanzables desde el origen."""
    return _recorrer(grafo, origen)[2]


def traza_dfs(grafo, origen):
    """Filas (Tiempo, Descubrimiento, Finalizado, Padres, Pila, Vecinos) paso a paso."""
    return _recorrer(grafo, origen)[0]


def resumen_dfs(grafo, origen):
    """Filas (Vértice, Padre, desc., Final, 'd/f') ordenadas por vértice, como en el cuaderno."""
    tiempos = _recorrer(grafo, origen)[1]
    filas = []
    for nodo, (padre, d, f) in sorted(tiempos.items()):
        filas.append((nodo, padre if padre is not None else "—", d, f, f"{d}/{f}"))
    return filas


def conectividad(grafo, origen):
    """Alcanzables desde el origen, nodos aislados y componentes (red vista sin dirección).

    - alcanzables: nodos que el DFS visita desde el origen (siguiendo el sentido de las aristas).
    - aislados: nodos sin ninguna arista activa, ni de entrada ni de salida.
    - componentes: componentes débilmente conexas (se ignora el sentido de las aristas).
    """
    _exigir_origen(grafo, origen)
    orden = dfs(grafo, origen)
    alcanzables = sorted(orden, key=orden.get)

    # Lista de adyacencia no dirigida (solo aristas activas)
    vecinos_nd = {n: set() for n in grafo.nodos()}
    for u, v, _, _, _ in grafo.aristas(solo_activas=True):
        vecinos_nd[u].add(v)
        vecinos_nd[v].add(u)

    aislados = [n for n in grafo.nodos() if not vecinos_nd[n]]

    componentes = []
    visto = set()
    for inicio in grafo.nodos():
        if inicio in visto:
            continue
        comp = []
        pila = [inicio]
        visto.add(inicio)
        while pila:
            u = pila.pop()
            comp.append(u)
            for v in sorted(vecinos_nd[u]):
                if v not in visto:
                    visto.add(v)
                    pila.append(v)
        componentes.append(sorted(comp))

    return {"alcanzables": alcanzables, "aislados": aislados, "componentes": componentes}


def tiene_ciclos(grafo, ignorar_doble_sentido=False):
    """True si el grafo DIRIGIDO tiene un ciclo (arista hacia un nodo gris).

    Con ignorar_doble_sentido=True no cuenta como ciclo una calle de doble sentido
    (u->v y v->u), que en este proyecto se modela con dos aristas.
    """
    BLANCO, GRIS, NEGRO = 0, 1, 2
    color = {n: BLANCO for n in grafo.nodos()}
    padre = {}

    for raiz in grafo.nodos():
        if color[raiz] != BLANCO:
            continue
        color[raiz] = GRIS
        padre[raiz] = None
        pila = [(raiz, iter(_vecinos_ordenados(grafo, raiz)))]
        while pila:
            u, it = pila[-1]
            avanzo = False
            for v in it:
                if color[v] == GRIS:
                    if ignorar_doble_sentido and v == padre[u]:
                        continue            # solo es la vuelta de una calle de doble sentido
                    return True
                if color[v] == BLANCO:
                    color[v] = GRIS
                    padre[v] = u
                    pila.append((v, iter(_vecinos_ordenados(grafo, v))))
                    avanzo = True
                    break
            if not avanzo:
                color[u] = NEGRO
                pila.pop()
    return False
