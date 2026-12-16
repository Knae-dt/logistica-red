"""Fachada entre el núcleo (core) y la interfaz (gui).

La GUI solo debe hablar con esta clase, nunca con los algoritmos directamente.
"""

from core import cargador, estadisticas
from core.errores import ErrorGrafo, NodoInexistenteError


class RedService:
    def estadisticas(self, solo_activas=True):
        return estadisticas.calcular(self.grafo, solo_activas)
    def __init__(self):
        self._grafo = None
        self._matriz = None

    # ---------- Carga ----------
    def cargar_csv(self, ruta_nodos, ruta_aristas):
        return self._establecer(cargador.cargar_csv(ruta_nodos, ruta_aristas))

    def cargar_json(self, ruta):
        return self._establecer(cargador.cargar_json(ruta))

    def cargar_carpeta(self, carpeta):
        return self._establecer(cargador.cargar_carpeta(carpeta))

    def _establecer(self, grafo):
        # Solo se reemplaza la red si la carga fue exitosa.
        self._grafo = grafo
        self._matriz = None
        return self.resumen()

    # ---------- Estado ----------
    def hay_red(self):
        return self._grafo is not None

    @property
    def grafo(self):
        if self._grafo is None:
            raise ErrorGrafo("Primero debes cargar una red")
        return self._grafo

    def resumen(self):
        g = self.grafo
        por_tipo = {}
        for n in g.nodos():
            tipo = g.info_nodo(n)["tipo"]
            por_tipo[tipo] = por_tipo.get(tipo, 0) + 1
        aristas = g.aristas()
        con_aristas = set()
        for origen, destino, *_ in aristas:
            con_aristas.add(origen)
            con_aristas.add(destino)
        return {
            "nodos": g.num_nodos(),
            "aristas": g.num_aristas(),
            "aristas_activas": sum(1 for a in aristas if a[4]),
            "nodos_por_tipo": por_tipo,
            "nodos_sin_aristas": [n for n in g.nodos() if n not in con_aristas],
        }

    # ---------- Estructuras y algoritmos ----------
    def matriz(self):
        from core.matriz import MatrizAdyacencia          # Integrante 2
        if self._matriz is None:
            self._matriz = MatrizAdyacencia(self.grafo)
        return self._matriz

    def bfs(self, origen, destino=None):
        from core.bfs import bfs, ruta_bfs                # Integrante 2
        g = self._exigir_nodo(origen)
        if destino is not None:
            self._exigir_nodo(destino)
        recorrido = bfs(g, origen)
        ruta = ruta_bfs(recorrido, origen, destino) if destino is not None else None
        return {"recorrido": recorrido, "ruta": ruta}

    def dfs(self, origen):
        from core.dfs import dfs, conectividad, tiene_ciclos   # Integrante 3
        g = self._exigir_nodo(origen)
        return {
            "orden": dfs(g, origen),
            "conectividad": conectividad(g, origen),
            "tiene_ciclos": tiene_ciclos(g),
        }

    def traza_dfs(self, origen):
        # Obtiene la tabla paso a paso del DFS (Tiempo, Descubrimiento, Finalizado, Padres, Pila, Vecinos)
        from core.dfs import traza_dfs                    # Integrante 3
        self._exigir_nodo(origen)
        return traza_dfs(self.grafo, origen)

    def resumen_dfs(self, origen):
        # Obtiene la matriz resumen (Vertice, Padre, desc., Final, d/f)
        from core.dfs import resumen_dfs                  # Integrante 3
        self._exigir_nodo(origen)
        return resumen_dfs(self.grafo, origen)

    def mst(self):
        from core.mst import kruskal                      # Integrante 4
        aristas, costo = kruskal(self.grafo)
        return {"aristas": aristas, "costo_total": costo}

    def _exigir_nodo(self, id):
        g = self.grafo
        if not g.existe_nodo(id):
            raise NodoInexistenteError(f"El nodo '{id}' no existe en la red")
        return g


    def traza_bfs(self, origen):
        # Obtiene la traza paso a paso desde el modulo core
        from core.bfs import traza_bfs

        return traza_bfs(self.grafo, origen)

    def matriz_adyacencia_vista(self):
        # Construye encabezados y filas de la matriz para la tabla
        matriz_obj = self.matriz()
        nodos = self.grafo.nodos()
        filas = []

        for origen in nodos:
            fila = []
            for destino in nodos:
                if matriz_obj.hay_arista(origen, destino):
                    fila.append("1")
                else:
                    fila.append("0")
            filas.append(fila)

        return nodos, filas

    def lista_adyacencia_vista(self, inicio=None):
        # Construye las filas de la lista de adyacencia con flechas y null
        grafo_actual = self.grafo
        todos_nodos = grafo_actual.nodos()

        if inicio and inicio in todos_nodos:
            orden_nodos = [inicio] + [n for n in todos_nodos if n != inicio]
        else:
            orden_nodos = todos_nodos

        lineas = []
        for nodo in orden_nodos:
            vecinos = [
                dest for dest, _, _, _ in grafo_actual.vecinos(nodo, solo_activas=True)
            ]
            if vecinos:
                cadena = " -> ".join(vecinos) + " -> null"
            else:
                cadena = "null"
            lineas.append(f"{nodo} -> {cadena}")

        return "\n".join(lineas)


    