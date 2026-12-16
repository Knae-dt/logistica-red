"""Ventana principal: pestañas a la izquierda y vista del grafo a la derecha."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QMainWindow, QSplitter, QTabWidget

from gui.paneles.panel_carga import PanelCarga
from gui.paneles.panel_estadisticas import PanelEstadisticas
from gui.paneles.panel_bfs import PanelBfs
from gui.paneles.panel_dfs import PanelDfs
from gui.paneles.panel_mst import PanelMst

class _VistaPendiente(QLabel):
    """Marcador de posición. El Integrante 4 lo reemplaza por VistaGrafo.

    VistaGrafo debe tener estos mismos métodos, así los paneles de los demás
    ya pueden llamarlos sin que el programa falle.
    """

    def __init__(self):
        super().__init__("Aquí irá la vista del grafo\n(la implementa el Integrante 4)")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumWidth(450)

    def dibujar(self, grafo): pass
    def resaltar_ruta(self, nodos): pass            # lista de ids, en orden
    def resaltar_aristas(self, aristas): pass       # lista de (origen, destino, ...)
    def limpiar_resaltado(self): pass


class _PanelPendiente(QLabel):
    """Marcador de posición para los paneles de BFS, DFS y MST."""

    def __init__(self, titulo):
        super().__init__(f"Panel {titulo}: pendiente")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)


class VentanaPrincipal(QMainWindow):
    def __init__(self, servicio):
        super().__init__()
        self.servicio = servicio
        self.setWindowTitle("Optimizador de Red Logística y Distribución Urbana")
        self.resize(1200, 700)

        # Vista del grafo (derecha). Integrante 4: reemplazar por VistaGrafo().
        self.vista = _VistaPendiente()

        # Pestañas (izquierda)
        self.tabs = QTabWidget()
        self.panel_carga = PanelCarga(servicio)
        self.panel_carga.red_cargada.connect(self._al_cargar_red)
        self.tabs.addTab(self.panel_carga, "Carga")

        # Cada integrante reemplaza su línea por su panel real, por ejemplo:
        #   self._agregar_panel("BFS", PanelBfs(servicio, self.vista))
        self._agregar_panel("BFS", PanelBfs(servicio, self.vista))  # Integrante 2
        self._agregar_panel("DFS", PanelDfs(servicio, self.vista))  # Integrante 3
        self._agregar_panel("MST", PanelMst(servicio, self.vista))  # Integrante 4
        self._agregar_panel("Estadísticas", PanelEstadisticas(servicio))

        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.addWidget(self.tabs)
        divisor.addWidget(self.vista)
        divisor.setStretchFactor(0, 1)
        divisor.setStretchFactor(1, 2)
        self.setCentralWidget(divisor)

        self.statusBar().showMessage("Carga una red para comenzar")

    def _agregar_panel(self, titulo, panel):
        indice = self.tabs.addTab(panel, titulo)
        self.tabs.setTabEnabled(indice, False)      # se habilita al cargar una red

    def _al_cargar_red(self):
        grafo = self.servicio.grafo
        self.vista.dibujar(grafo)
        for i in range(1, self.tabs.count()):
            self.tabs.setTabEnabled(i, True)
            panel = self.tabs.widget(i)
            if hasattr(panel, "actualizar"):        # si el panel lo define, se refresca
                panel.actualizar()
        self.statusBar().showMessage(
            f"Red cargada: {grafo.num_nodos()} nodos, {grafo.num_aristas()} aristas")