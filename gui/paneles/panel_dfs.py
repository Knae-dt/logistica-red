"""Panel de recorrido DFS: tabla paso a paso, matriz/lista de adyacencia y matriz resumen d/f."""

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QGroupBox,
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
from gui.estado import anunciar_estado
from gui.totales_matriz import agregar_totales

COLUMNAS_PASOS = ["Tiempo", "Descubrimiento", "Finalizado", "Padres", "Pila", "Vecinos"]
COLUMNAS_RESUMEN = ["Vértice", "Padre", "desc.", "Final", "d/f"]


def _crear_tabla(columnas):
    # Tabla de solo lectura con barras de desplazamiento, igual que en el panel BFS
    tabla = QTableWidget(0, len(columnas))
    tabla.setHorizontalHeaderLabels(columnas)
    tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    tabla.setAlternatingRowColors(True)
    tabla.verticalHeader().setVisible(False)
    tabla.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    tabla.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    return tabla


def _celda(texto):
    item = QTableWidgetItem(str(texto))
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    return item


class PanelDfs(QWidget):
    calculo_iniciado = Signal()

    def __init__(self, servicio, vista=None, parent=None):
        super().__init__(parent)
        self.servicio = servicio
        self.vista = vista
        self._ultimo_orden = {}
        self._ultimas_aristas_arbol = []
        self._pasos = []
        self._indice_paso = -1
        self._temporizador = QTimer(self)
        self._temporizador.setInterval(800)
        self._temporizador.timeout.connect(self._avanzar_paso)

        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(10, 10, 10, 10)
        layout_principal.setSpacing(8)

        grupo_controles = QGroupBox("Recorrido DFS")
        layout_controles = QVBoxLayout(grupo_controles)
        layout_controles.setContentsMargins(10, 10, 10, 10)
        layout_controles.setSpacing(6)

        # Origen y boton de ejecucion en una sola fila
        fila_origen = QHBoxLayout()
        fila_origen.addWidget(QLabel("Origen:"))
        self.combo_origen = QComboBox()
        self.combo_origen.setToolTip("Nodo de origen del recorrido DFS")
        self.combo_origen.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        fila_origen.addWidget(self.combo_origen, stretch=1)
        layout_controles.addLayout(fila_origen)

        fila_ejecutar = QHBoxLayout()
        fila_ejecutar.addStretch(1)
        self.btn_ejecutar = QPushButton("Ejecutar recorrido DFS")
        self.btn_ejecutar.setMinimumWidth(260)
        self.btn_ejecutar.setMinimumHeight(34)
        self.btn_ejecutar.setProperty("boton", "primario")
        self.btn_ejecutar.setToolTip("Ejecutar el recorrido DFS desde el origen")
        self.btn_ejecutar.clicked.connect(self._al_ejecutar_dfs)
        fila_ejecutar.addWidget(self.btn_ejecutar)
        fila_ejecutar.addStretch(1)
        layout_controles.addLayout(fila_ejecutar)

        # Controles de reproduccion paso a paso
        fila_pasos = QHBoxLayout()
        self.btn_reiniciar = QPushButton("Reiniciar")
        self.btn_reiniciar.setToolTip("Volver al primer paso del recorrido")
        self.btn_anterior = QPushButton("Anterior")
        self.btn_anterior.setToolTip("Retroceder al paso anterior")
        self.btn_siguiente = QPushButton("Siguiente")
        self.btn_siguiente.setToolTip("Avanzar al siguiente paso")
        self.btn_reproducir = QPushButton("Reproducir")
        self.btn_reproducir.setToolTip("Reproducir o pausar los pasos automáticamente")
        self.lbl_paso = QLabel("Paso 0 de 0")
        self.btn_reiniciar.clicked.connect(self._reiniciar_pasos)
        self.btn_anterior.clicked.connect(self._paso_anterior)
        self.btn_siguiente.clicked.connect(self._paso_siguiente)
        self.btn_reproducir.clicked.connect(self._alternar_reproduccion)
        fila_pasos.addWidget(self.btn_reiniciar)
        fila_pasos.addWidget(self.btn_anterior)
        fila_pasos.addWidget(self.btn_siguiente)
        fila_pasos.addWidget(self.btn_reproducir)
        fila_pasos.addWidget(self.lbl_paso)
        fila_pasos.addStretch(1)
        layout_controles.addLayout(fila_pasos)
        layout_principal.addWidget(grupo_controles)

        self.lbl_descripcion = QLabel("")
        self.lbl_descripcion.setWordWrap(True)
        layout_principal.addWidget(self.lbl_descripcion)

        # Informacion de conectividad y ciclos
        self.lbl_info = QLabel("Conectividad: -")
        self.lbl_info.setWordWrap(True)
        self.lbl_info.setProperty("rol", "resumen")
        layout_principal.addWidget(self.lbl_info)

        # Tabla de ejecucion paso a paso
        self.tabla_pasos = _crear_tabla(COLUMNAS_PASOS)
        self.tabla_pasos.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.tabla_pasos.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.tabla_pasos.cellClicked.connect(self._al_clic_fila)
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
        self._actualizar_controles()

    # ---------- Ciclo de vida ----------
    def actualizar(self):
        # Se llama al cargar una red nueva: rellena el origen y limpia estados previos
        self._detener_temporizador()
        self._pasos = []
        self._indice_paso = -1
        self.lbl_paso.setText("Paso 0 de 0")
        self.lbl_descripcion.setText("")
        self._actualizar_controles()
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
        self.calculo_iniciado.emit()
        self._detener_temporizador()

        try:
            resultado = self.servicio.dfs(origen)
            pasos = self.servicio.traza_dfs(origen)
            resumen = self.servicio.resumen_dfs(origen)
            pasos_estructura = self.servicio.pasos_dfs(origen)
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
        self._pasos = pasos_estructura
        self._indice_paso = -1
        self._ir_a_paso(0)
        self._cargar_lista()

        ciclos = "sí" if resultado.get("tiene_ciclos") else "no"
        anunciar_estado(
            self,
            f"DFS ejecutado desde {origen}: {len(self._pasos)} pasos, ciclos: {ciclos}",
        )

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

    # ---------- Reproduccion paso a paso ----------
    def _ir_a_paso(self, indice):
        if not self._pasos:
            self._actualizar_controles()
            return
        indice = max(0, min(indice, len(self._pasos) - 1))
        self._indice_paso = indice
        paso = self._pasos[indice]
        self.lbl_paso.setText(f"Paso {indice + 1} de {len(self._pasos)}")
        self.lbl_descripcion.setText(paso.get("descripcion", ""))
        self.tabla_pasos.selectRow(indice)
        item = self.tabla_pasos.item(indice, 0)
        if item is not None:
            self.tabla_pasos.scrollToItem(item)
        if self.vista is not None:
            if hasattr(self.vista, "pintar_paso"):
                self.vista.pintar_paso(paso)
            elif hasattr(self.vista, "pintar_recorrido_dfs"):
                self.vista.pintar_recorrido_dfs(
                    self.combo_origen.currentText(),
                    self._ultimo_orden,
                    self._ultimas_aristas_arbol,
                )
        self._actualizar_controles()

    def _actualizar_controles(self):
        hay = bool(self._pasos) and 0 <= self._indice_paso < len(self._pasos)
        self.btn_reiniciar.setEnabled(hay)
        self.btn_anterior.setEnabled(hay and self._indice_paso > 0)
        self.btn_siguiente.setEnabled(
            hay and self._indice_paso < len(self._pasos) - 1
        )
        self.btn_reproducir.setEnabled(hay and len(self._pasos) > 1)

    def _detener_temporizador(self):
        if self._temporizador.isActive():
            self._temporizador.stop()
        if hasattr(self, "btn_reproducir"):
            self.btn_reproducir.setText("Reproducir")

    def _al_clic_fila(self, fila, _columna):
        if 0 <= fila < len(self._pasos):
            self._detener_temporizador()
            self._ir_a_paso(fila)

    def _reiniciar_pasos(self):
        if not self._pasos:
            return
        self._detener_temporizador()
        self._ir_a_paso(0)

    def _paso_anterior(self):
        if self._pasos and self._indice_paso > 0:
            self._detener_temporizador()
            self._ir_a_paso(self._indice_paso - 1)

    def _paso_siguiente(self):
        if self._pasos and self._indice_paso < len(self._pasos) - 1:
            self._detener_temporizador()
            self._ir_a_paso(self._indice_paso + 1)

    def _alternar_reproduccion(self):
        if not self._pasos:
            return
        if self._temporizador.isActive():
            self._detener_temporizador()
            return
        if self._indice_paso >= len(self._pasos) - 1:
            self._ir_a_paso(0)
        self._temporizador.start()
        self.btn_reproducir.setText("Pausar")

    def _avanzar_paso(self):
        if not self._pasos:
            self._detener_temporizador()
            return
        if self._indice_paso < len(self._pasos) - 1:
            self._ir_a_paso(self._indice_paso + 1)
        if self._indice_paso >= len(self._pasos) - 1:
            self._detener_temporizador()

    def detener_reproduccion(self):
        self._detener_temporizador()

    def hideEvent(self, event):
        self._detener_temporizador()
        super().hideEvent(event)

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
            totales_fila, totales_columna, total_general = (
                self.servicio.totales_matriz_adyacencia()
            )
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return

        if not nodos:
            self.tabla_matriz.setRowCount(0)
            self.tabla_matriz.setColumnCount(0)
            return

        agregar_totales(
            self.tabla_matriz,
            nodos,
            totales_fila,
            totales_columna,
            total_general,
        )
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
