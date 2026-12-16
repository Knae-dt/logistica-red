"""Panel de recorrido DFS: tabla paso a paso, matriz/lista de adyacencia y matriz resumen d/f."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.errores import ErrorGrafo, NodoInexistenteError

COLUMNAS_PASOS = ["Tiempo", "Descubrimiento", "Finalizado", "Padres", "Pila", "Vecinos"]
COLUMNAS_RESUMEN = ["Vértice", "Padre", "desc.", "Final", "d/f"]


def _crear_tabla(columnas):
    # Tabla de solo lectura con barras de desplazamiento, igual que en el panel BFS
    tabla = QTableWidget(0, len(columnas))
    tabla.setHorizontalHeaderLabels(columnas)
    tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    tabla.verticalHeader().setVisible(False)
    tabla.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    tabla.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    return tabla


def _celda(texto):
    item = QTableWidgetItem(str(texto))
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    return item


class PanelDfs(QWidget):
    def __init__(self, servicio, vista=None, parent=None):
        super().__init__(parent)
        self.servicio = servicio
        self.vista = vista
        self._ultimo_orden = {}
        self._ultimas_aristas_arbol = []

        layout_principal = QVBoxLayout(self)

        # Origen y boton de ejecucion en una sola fila
        fila_origen = QHBoxLayout()
        fila_origen.addWidget(QLabel("Origen:"))
        self.combo_origen = QComboBox()
        self.combo_origen.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        fila_origen.addWidget(self.combo_origen, stretch=1)
        layout_principal.addLayout(fila_origen)

        fila_ejecutar = QHBoxLayout()
        fila_ejecutar.addStretch(1)
        self.btn_ejecutar = QPushButton("Ejecutar recorrido DFS")
        self.btn_ejecutar.setMinimumWidth(260)
        self.btn_ejecutar.setMinimumHeight(34)
        self.btn_ejecutar.clicked.connect(self._al_ejecutar_dfs)
        fila_ejecutar.addWidget(self.btn_ejecutar)
        fila_ejecutar.addStretch(1)
        layout_principal.addLayout(fila_ejecutar)

        # Informacion de conectividad y ciclos
        self.lbl_info = QLabel("Conectividad: -")
        self.lbl_info.setWordWrap(True)
        layout_principal.addWidget(self.lbl_info)

        # Tabla de ejecucion paso a paso
        self.tabla_pasos = _crear_tabla(COLUMNAS_PASOS)
        cabecera = self.tabla_pasos.horizontalHeader()
        cabecera.setMinimumSectionSize(70)
        cabecera.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        cabecera.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        cabecera.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        for col, ancho in ((1, 110), (2, 90), (3, 80), (4, 110)):
            self.tabla_pasos.setColumnWidth(col, ancho)
        layout_principal.addWidget(self.tabla_pasos, stretch=3)

        # Tres pestanas inferiores
        self.pestanas = QTabWidget()

        self.tabla_matriz = _crear_tabla([])
        self.tabla_matriz.verticalHeader().setVisible(True)
        self.tabla_matriz.horizontalHeader().setDefaultSectionSize(54)
        self.tabla_matriz.verticalHeader().setDefaultSectionSize(32)
        self.pestanas.addTab(self.tabla_matriz, "Matriz Adyacencia")

        self.texto_lista = QTextEdit()
        self.texto_lista.setReadOnly(True)
        self.pestanas.addTab(self.texto_lista, "Lista adyacencia")

        self.tabla_resumen = _crear_tabla(COLUMNAS_RESUMEN)
        self.tabla_resumen.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.pestanas.addTab(self.tabla_resumen, "Matriz Resumen DFS d/f")

        self.pestanas.currentChanged.connect(self._al_cambiar_pestana)
        layout_principal.addWidget(self.pestanas, stretch=3)

    # ---------- Ciclo de vida ----------
    def actualizar(self):
        # Se llama al cargar una red nueva: rellena el origen y limpia estados previos
        self.combo_origen.clear()
        try:
            nodos = self.servicio.grafo.nodos()
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return

        self.combo_origen.addItems(nodos)
        self.lbl_info.setText("Conectividad: -")
        self.tabla_pasos.setRowCount(0)
        self.tabla_resumen.setRowCount(0)
        self._ultimo_orden = {}
        self._ultimas_aristas_arbol = []

        if self.vista is not None and hasattr(self.vista, "limpiar_resaltado"):
            self.vista.limpiar_resaltado()

        self._cargar_matriz()
        self._cargar_lista()
        self.pestanas.setCurrentIndex(0)

    # ---------- Ejecucion ----------
    def _al_ejecutar_dfs(self):
        origen = self.combo_origen.currentText()
        if not origen:
            return

        try:
            resultado = self.servicio.dfs(origen)
            pasos = self.servicio.traza_dfs(origen)
            resumen = self.servicio.resumen_dfs(origen)
        except (ErrorGrafo, NodoInexistenteError) as error:
            QMessageBox.warning(self, "Error en DFS", str(error))
            return

        self._ultimo_orden = resultado.get("orden", {})
        self._mostrar_conectividad(resultado)
        self._llenar_tabla(self.tabla_pasos, pasos)
        self._llenar_tabla(self.tabla_resumen, resumen)
        self._ultimas_aristas_arbol = [
            (padre, vertice) for vertice, padre, *_ in resumen if padre != "—"
        ]
        self._actualizar_vista_companero(origen)
        self._cargar_lista()

    def _mostrar_conectividad(self, resultado):
        info = resultado.get("conectividad", {})
        alcanzables = info.get("alcanzables", [])
        aislados = info.get("aislados", [])
        componentes = info.get("componentes", [])
        ciclos = "Sí" if resultado.get("tiene_ciclos") else "No"
        texto_comp = "; ".join("{" + ", ".join(c) + "}" for c in componentes)
        self.lbl_info.setText(
            f"Alcanzables ({len(alcanzables)}): {', '.join(alcanzables) or '-'}\n"
            f"Aislados: {', '.join(aislados) or 'ninguno'}\n"
            f"Componentes ({len(componentes)}): {texto_comp or '-'}\n"
            f"¿Hay ciclos?: {ciclos}"
        )

    @staticmethod
    def _llenar_tabla(tabla, filas):
        tabla.setRowCount(len(filas))
        for i, fila in enumerate(filas):
            for j, valor in enumerate(fila):
                tabla.setItem(i, j, _celda(valor))
        tabla.resizeRowsToContents()

    def _actualizar_vista_companero(self, origen):
        # Gancho para el Integrante 4: arbol DFS y recorrido sobre el grafo
        if self.vista is None:
            return

        if hasattr(self.vista, "limpiar_resaltado"):
            self.vista.limpiar_resaltado()
        if self._ultimas_aristas_arbol and hasattr(self.vista, "resaltar_aristas"):
            self.vista.resaltar_aristas(self._ultimas_aristas_arbol)
        if hasattr(self.vista, "pintar_recorrido_dfs"):
            self.vista.pintar_recorrido_dfs(
                origen, self._ultimo_orden, self._ultimas_aristas_arbol
            )

    # ---------- Matriz y lista de adyacencia ----------
    def _al_cambiar_pestana(self, indice):
        # Refresca el contenido de la pestana al abrirla, como los botones del BFS
        if indice == 0:
            self._cargar_matriz()
        elif indice == 1:
            self._cargar_lista()

    def _cargar_matriz(self):
        try:
            nodos, filas = self.servicio.matriz_adyacencia_vista()
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return

        total = len(nodos)
        self.tabla_matriz.setRowCount(total)
        self.tabla_matriz.setColumnCount(total)
        self.tabla_matriz.setHorizontalHeaderLabels(nodos)
        self.tabla_matriz.setVerticalHeaderLabels(nodos)
        for i, fila in enumerate(filas):
            self.tabla_matriz.setRowHeight(i, 32)
            self.tabla_matriz.setColumnWidth(i, 54)
            for j, valor in enumerate(fila):
                self.tabla_matriz.setItem(i, j, _celda(valor))

    def _cargar_lista(self):
        try:
            texto = self.servicio.lista_adyacencia_vista(inicio=self.combo_origen.currentText())
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return
        self.texto_lista.setPlainText(texto)
