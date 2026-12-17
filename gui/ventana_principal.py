"""Ventana principal: pestañas a la izquierda y vista del grafo a la derecha."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QLabel,
    QMainWindow,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from gui.paneles.panel_carga import PanelCarga
from gui.paneles.panel_estadisticas import PanelEstadisticas
from gui.paneles.panel_bfs import PanelBfs
from gui.paneles.panel_dfs import PanelDfs
from gui.paneles.panel_mst import PanelMst
from gui.vista_grafo import VistaGrafo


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

        # Vista del grafo (derecha).
        self.vista = VistaGrafo()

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

        # Cambiar de pestaña o lanzar otro cálculo detiene cualquier reproducción
        self.tabs.currentChanged.connect(self._al_cambiar_pestana)
        for i in range(1, self.tabs.count()):
            panel = self.tabs.widget(i)
            if hasattr(panel, "calculo_iniciado"):
                panel.calculo_iniciado.connect(self._detener_reproducciones)

        divisor = QSplitter(Qt.Orientation.Horizontal)
        divisor.addWidget(self.tabs)
        divisor.addWidget(self.vista)
        divisor.setStretchFactor(0, 1)
        divisor.setStretchFactor(1, 2)

        contenedor = QWidget()
        layout_central = QVBoxLayout(contenedor)
        layout_central.setContentsMargins(0, 0, 0, 0)
        layout_central.setSpacing(0)
        layout_central.addWidget(self._crear_cabecera())
        layout_central.addWidget(divisor, stretch=1)
        self.setCentralWidget(contenedor)

        self.statusBar().showMessage("Carga una red para comenzar")

    def _crear_cabecera(self):
        cabecera = QFrame()
        cabecera.setObjectName("cabeceraApp")
        cabecera.setFixedHeight(56)
        cabecera.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QVBoxLayout(cabecera)
        layout.setContentsMargins(14, 5, 14, 5)
        layout.setSpacing(0)

        self.lbl_titulo_app = QLabel("Optimizador de Red Logística")
        self.lbl_titulo_app.setObjectName("tituloApp")
        self.lbl_subtitulo_app = QLabel("Distribución urbana · EDA II")
        self.lbl_subtitulo_app.setObjectName("subtituloApp")
        layout.addWidget(self.lbl_titulo_app)
        layout.addWidget(self.lbl_subtitulo_app)
        return cabecera

    def _agregar_panel(self, titulo, panel):
        indice = self.tabs.addTab(panel, titulo)
        self.tabs.setTabEnabled(indice, False)      # se habilita al cargar una red

    def _al_cambiar_pestana(self, _indice):
        self._detener_reproducciones()

    def _detener_reproducciones(self):
        for i in range(1, self.tabs.count()):
            panel = self.tabs.widget(i)
            if hasattr(panel, "detener_reproduccion"):
                panel.detener_reproduccion()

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