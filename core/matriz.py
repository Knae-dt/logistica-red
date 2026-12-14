"""Matriz de adyacencia construida a partir de un Grafo dirigido y ponderado."""

from core.errores import NodoInexistenteError


class MatrizAdyacencia:
    """Representa la red como una matriz |V|x|V| de costos usando listas de Python.

    Decisiones de diseño:
    - Se usan listas anidadas de Python (sin NumPy) para medir el
      consumo de memoria O(|V|^2) frente a la lista de adyacencia.
    - Se cargan únicamente las aristas activas ('solo_activas=True') para que la
      matriz refleje la red operativa vigente y coincida con los recorridos.
    - Si no existe arista activa 'u -> v', o si 'u' o 'v' no pertenecen al
      grafo, 'peso(u, v)' devuelve 'None' y 'hay_arista(u, v)' devuelve 'False'.
    """

    def __init__(self, grafo):
        nodos = grafo.nodos()
        total = len(nodos)
        self._indice = {nodo_id: idx for idx, nodo_id in enumerate(nodos)}
        self._matriz = [[None for _ in range(total)] for _ in range(total)]

        for origen in nodos:
            fila = self._indice[origen]
            try:
                vecinos_activos = grafo.vecinos(origen, solo_activas=True)
            except NodoInexistenteError:
                continue

            for destino, costo, _capacidad, _activa in vecinos_activos:
                col = self._indice.get(destino)
                if col is not None:
                    self._matriz[fila][col] = costo

    def hay_arista(self, u, v) -> bool:
        """Devuelve `True` si existe una arista activa dirigida de `u` a `v`."""
        fila = self._indice.get(u)
        col = self._indice.get(v)
        if fila is None or col is None:
            return False
        return self._matriz[fila][col] is not None

    def peso(self, u, v):
        """Devuelve el costo (`costo_distancia`) de `u -> v`, o `None` si no hay."""
        fila = self._indice.get(u)
        col = self._indice.get(v)
        if fila is None or col is None:
            return None
        return self._matriz[fila][col]