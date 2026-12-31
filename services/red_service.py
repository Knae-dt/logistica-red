"""Fachada entre el núcleo (core) y la interfaz (gui).

La GUI solo debe hablar con esta clase, nunca con los algoritmos directamente.
"""

from math import fsum

from core import cargador, estadisticas
from core.errores import ErrorGrafo, NodoInexistenteError


def _formatear_peso_vista(valor):
    # Máximo 2 decimales, sin ceros sobrantes
    texto = f"{valor:.2f}".rstrip("0").rstrip(".")
    return "0" if texto in ("", "-0") else texto


def _sumar_filas(filas):
    # Totales enteros de grados (matriz 0/1): filas, columnas y total general
    totales_fila = [sum(int(valor) for valor in fila) for fila in filas]
    columnas = len(filas[0]) if filas else 0
    totales_columna = [
        sum(int(filas[i][j]) for i in range(len(filas)))
        for j in range(columnas)
    ]
    return totales_fila, totales_columna, sum(totales_fila)


def _sumar_filas_pesos(filas):
    # Totales numéricos de pesos: filas, columnas y total general
    totales_fila = [fsum(float(valor) for valor in fila) for fila in filas]
    columnas = len(filas[0]) if filas else 0
    totales_columna = [
        fsum(float(filas[i][j]) for i in range(len(filas)))
        for j in range(columnas)
    ]
    return totales_fila, totales_columna, fsum(totales_fila)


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

    def es_dirigida(self):
        # True si alguna arista activa no tiene inversa activa con igual costo
        activas = {
            (origen, destino): costo
            for origen, destino, costo, _capacidad, _activa in self.grafo.aristas(
                solo_activas=True
            )
        }
        for (origen, destino), costo in activas.items():
            costo_inverso = activas.get((destino, origen))
            if costo_inverso is None or abs(float(costo) - float(costo_inverso)) > 1e-9:
                return True
        return False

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

    def pasos_bfs(self, origen, destino=None):
        # Fotos paso a paso del BFS para animar la vista
        from core.pasos import pasos_bfs
        g = self._exigir_nodo(origen)
        if destino is not None:
            self._exigir_nodo(destino)
        return pasos_bfs(g, origen, destino)

    def pasos_dfs(self, origen):
        # Fotos paso a paso del DFS para animar la vista
        from core.pasos import pasos_dfs
        g = self._exigir_nodo(origen)
        return pasos_dfs(g, origen)

    def _nodos_mst(self, solo_troncal):
        # Red troncal: solo bodegas y centros; si no, todos los nodos
        g = self.grafo
        if not solo_troncal:
            return g.nodos()
        return [
            n for n in g.nodos()
            if g.info_nodo(n)["tipo"] in ("bodega", "centro")
        ]

    def _preparar_mst(self, algoritmo, origen, solo_troncal):
        # Valida algoritmo y origen, y devuelve (g, origen, considerados)
        algoritmo = str(algoritmo).lower()
        if algoritmo not in ("kruskal", "prim"):
            raise ErrorGrafo(f"Algoritmo MST desconocido: {algoritmo}")
        g = self.grafo
        considerados = self._nodos_mst(solo_troncal)
        if not considerados:
            raise ErrorGrafo("No hay nodos bodega o centro para el MST")
        if origen is None:
            origen = considerados[0]
        else:
            self._exigir_nodo(origen)
            if origen not in considerados:
                raise ErrorGrafo(
                    f"El nodo '{origen}' no pertenece a los nodos considerados"
                )
        return algoritmo, g, origen, considerados

    def mst(self, algoritmo="kruskal", origen=None, solo_troncal=True):
        from core.mst import kruskal_detalle, prim          # Integrante 4
        algoritmo, g, origen, considerados = self._preparar_mst(
            algoritmo, origen, solo_troncal
        )
        conjunto = set(considerados)
        detalle_k = kruskal_detalle(g, conjunto)
        aristas_prim, costo_prim = prim(g, origen, conjunto)

        alcanzados = {origen}
        for u, v, _ in aristas_prim:
            alcanzados.add(u)
            alcanzados.add(v)
        no_alcanzados = sorted(n for n in considerados if n not in alcanzados)

        componentes = detalle_k["componentes"]
        if algoritmo == "kruskal":
            aristas = detalle_k["aristas"]
            costo_total = detalle_k["costo"]
            rechazadas = detalle_k["rechazadas"]
        else:
            aristas = aristas_prim
            costo_total = costo_prim
            # Rechazadas solo dentro de la componente alcanzada desde el origen
            rechazadas = kruskal_detalle(g, alcanzados)["rechazadas"]

        coinciden = None
        if componentes == 1:
            coinciden = abs(detalle_k["costo"] - costo_prim) <= 1e-9

        return {
            "algoritmo": algoritmo,
            "aristas": aristas,
            "costo_total": costo_total,
            "rechazadas": rechazadas,
            "componentes": componentes,
            "nodos_considerados": considerados,
            "nodos_no_alcanzados": no_alcanzados,
            "coinciden": coinciden,
        }

    def traza_mst(self, algoritmo, origen=None, solo_troncal=True):
        # Filas de la traza de Kruskal o Prim según el algoritmo pedido
        from core.mst import traza_kruskal, traza_prim      # Integrante 4
        algoritmo, g, origen, considerados = self._preparar_mst(
            algoritmo, origen, solo_troncal
        )
        if algoritmo == "kruskal":
            return traza_kruskal(g, set(considerados))
        return traza_prim(g, origen, set(considerados))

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

    def totales_matriz_adyacencia(self):
        # Totales de grados usando la matriz 0/1 (un 1 por arista activa)
        _nodos, filas = self.matriz_adyacencia_vista()
        return _sumar_filas(filas)

    def totales_matriz_pesos(self):
        # Totales de la matriz de pesos (sumas de costos por fila y columna)
        _nodos, filas = self.matriz_pesos_vista()
        totales_fila, totales_columna, total_general = _sumar_filas_pesos(
            filas
        )
        return (
            [_formatear_peso_vista(valor) for valor in totales_fila],
            [_formatear_peso_vista(valor) for valor in totales_columna],
            _formatear_peso_vista(total_general),
        )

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

    def matriz_pesos_vista(self):
        # Misma matriz que matriz_adyacencia_vista, pero con el costo en vez de "1"
        matriz_obj = self.matriz()
        nodos = self.grafo.nodos()
        filas = []

        for origen in nodos:
            fila = []
            for destino in nodos:
                peso = matriz_obj.peso(origen, destino)
                fila.append("0" if peso is None else _formatear_peso_vista(peso))
            filas.append(fila)

        return nodos, filas


    