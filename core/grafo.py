"""Grafo dirigido y ponderado con lista de adyacencia (estructura propia)."""

from core.errores import (
    NodoDuplicadoError,
    NodoInexistenteError,
    AristaInvalidaError,
)


class Grafo:
    def __init__(self):
        self._info = {}          # id -> {"nombre", "tipo", "x", "y"}
        self._adj = {}           # id -> lista de [destino, costo, capacidad, activa]
        self._num_aristas = 0

    # ---------- Nodos ----------
    def agregar_nodo(self, id, nombre, tipo, x=None, y=None):
        if id in self._info:
            raise NodoDuplicadoError(f"El nodo '{id}' ya existe")
        self._info[id] = {"nombre": nombre, "tipo": tipo, "x": x, "y": y}
        self._adj[id] = []

    def existe_nodo(self, id):
        return id in self._info

    def info_nodo(self, id):
        self._exigir_nodo(id)
        return dict(self._info[id])

    def nodos(self):
        return list(self._info)

    def num_nodos(self):
        return len(self._info)

    # ---------- Aristas ----------
    def agregar_arista(self, origen, destino, costo, capacidad, activa=True):
        self._exigir_nodo(origen)
        self._exigir_nodo(destino)
        if origen == destino:
            raise AristaInvalidaError(f"Arista de '{origen}' hacia sí mismo no permitida")
        if costo < 0 or capacidad < 0:
            raise AristaInvalidaError(f"Costo o capacidad negativos en {origen}->{destino}")
        if self._buscar(origen, destino) is not None:
            raise AristaInvalidaError(f"La arista {origen}->{destino} ya existe")
        self._adj[origen].append([destino, costo, capacidad, activa])
        self._num_aristas += 1

    def arista(self, origen, destino):
        """Devuelve (origen, destino, costo, capacidad, activa) o None."""
        a = self._buscar(origen, destino)
        if a is None:
            return None
        return (origen, destino, a[1], a[2], a[3])

    def set_activa(self, origen, destino, activa):
        """Habilita o deshabilita una arista (se usará en el Hito 2)."""
        a = self._buscar(origen, destino)
        if a is None:
            raise AristaInvalidaError(f"La arista {origen}->{destino} no existe")
        a[3] = activa

    def vecinos(self, id, solo_activas=False):
        """Lista de (destino, costo, capacidad, activa) de las aristas que salen de id."""
        self._exigir_nodo(id)
        return [
            (d, c, cap, act)
            for d, c, cap, act in self._adj[id]
            if act or not solo_activas
        ]

    def aristas(self, solo_activas=False):
        """Lista de (origen, destino, costo, capacidad, activa) de todo el grafo."""
        resultado = []
        for origen, lista in self._adj.items():
            for d, c, cap, act in lista:
                if act or not solo_activas:
                    resultado.append((origen, d, c, cap, act))
        return resultado

    def num_aristas(self):
        return self._num_aristas

    # ---------- Internos ----------
    def _exigir_nodo(self, id):
        if id not in self._info:
            raise NodoInexistenteError(f"El nodo '{id}' no existe")

    def _buscar(self, origen, destino):
        if origen not in self._adj:
            return None
        for a in self._adj[origen]:
            if a[0] == destino:
                return a
        return None

    def __repr__(self):
        return f"Grafo({self.num_nodos()} nodos, {self.num_aristas()} aristas)"