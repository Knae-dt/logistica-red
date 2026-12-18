"""Panel de recorrido BFS, matriz de adyacencia y lista de adyacencia."""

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
    QScrollArea,
    QSizePolicy,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.errores import ErrorGrafo, NodoInexistenteError
from gui.estado import anunciar_estado
from gui.totales_matriz import agregar_totales


class PanelBfs(QWidget):
    calculo_iniciado = Signal()

    def __init__(self, servicio, vista=None, parent=None):
        super().__init__(parent)
        self.servicio = servicio
        self.vista = vista
        self._ultimo_recorrido = {}
        self._ultima_ruta = []
        self._pasos = []
        self._indice_paso = -1
        self._temporizador = QTimer(self)
        self._temporizador.setInterval(800)
        self._temporizador.timeout.connect(self._avanzar_paso)

        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(10, 10, 10, 10)
        layout_principal.setSpacing(8)

        grupo_controles = QGroupBox("Recorrido BFS")
        layout_controles = QVBoxLayout(grupo_controles)
        layout_controles.setContentsMargins(10, 10, 10, 10)
        layout_controles.setSpacing(6)

        # Ubica origen y destino ocupando todo el ancho disponible
        fila_nodos = QHBoxLayout()
        fila_nodos.addWidget(QLabel("Origen:"))
        self.combo_origen = QComboBox()
        self.combo_origen.setToolTip("Nodo de origen del recorrido BFS")
        self.combo_origen.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        fila_nodos.addWidget(self.combo_origen, stretch=1)

        fila_nodos.addWidget(QLabel("Destino:"))
        self.combo_destino = QComboBox()
        self.combo_destino.setToolTip("Nodo de destino para calcular la ruta más corta")
        self.combo_destino.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        fila_nodos.addWidget(self.combo_destino, stretch=1)
        layout_controles.addLayout(fila_nodos)

        # Centra el boton principal para ejecutar el recorrido BFS
        fila_ejecutar = QHBoxLayout()
        fila_ejecutar.addStretch(1)
        self.btn_ejecutar = QPushButton("Ejecutar recorrido BFS")
        self.btn_ejecutar.setMinimumWidth(260)
        self.btn_ejecutar.setMinimumHeight(34)
        self.btn_ejecutar.setProperty("boton", "primario")
        self.btn_ejecutar.setToolTip(
            "Ejecutar el recorrido BFS desde el origen hasta el destino"
        )
        self.btn_ejecutar.clicked.connect(self._al_ejecutar_bfs)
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

        # Muestra la ruta mas corta encontrada en saltos
        self.lbl_ruta = QLabel("Ruta mas corta: -")
        self.lbl_ruta.setWordWrap(True)
        self.lbl_ruta.setProperty("rol", "resumen")
        layout_principal.addWidget(self.lbl_ruta)

        # Crea la tabla de traza paso a paso con barras de desplazamiento
        self.tabla_pasos = QTableWidget(0, 4)
        self.tabla_pasos.setHorizontalHeaderLabels(
            ["Paso", "Sale", "Accion vecinos", "Cola FIFO"]
        )
        self.tabla_pasos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla_pasos.setAlternatingRowColors(True)
        self.tabla_pasos.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )
        self.tabla_pasos.setSelectionMode(
            QAbstractItemView.SelectionMode.SingleSelection
        )
        self.tabla_pasos.cellClicked.connect(self._al_clic_fila)
        self.tabla_pasos.verticalHeader().setVisible(False)
        self.tabla_pasos.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tabla_pasos.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        cabecera_pasos = self.tabla_pasos.horizontalHeader()
        cabecera_pasos.setMinimumSectionSize(80)
        cabecera_pasos.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        cabecera_pasos.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        cabecera_pasos.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        cabecera_pasos.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)
        self.tabla_pasos.setColumnWidth(3, 160)
        layout_principal.addWidget(self.tabla_pasos, stretch=3)

        # Centra los dos botones para alternar entre matriz y lista
        fila_botones_extra = QHBoxLayout()
        fila_botones_extra.addStretch(1)
        self.btn_ver_matriz = QPushButton("Visualizar matriz adyacencia")
        self.btn_ver_matriz.setMinimumWidth(210)
        self.btn_ver_matriz.setToolTip("Mostrar la matriz de adyacencia de la red")
        self.btn_ver_matriz.clicked.connect(self._mostrar_matriz)
        fila_botones_extra.addWidget(self.btn_ver_matriz)

        self.btn_ver_lista = QPushButton("Visualizar lista adyacencia")
        self.btn_ver_lista.setMinimumWidth(210)
        self.btn_ver_lista.setToolTip("Mostrar la lista de adyacencia de la red")
        self.btn_ver_lista.clicked.connect(self._mostrar_lista)
        fila_botones_extra.addWidget(self.btn_ver_lista)
        fila_botones_extra.addStretch(1)
        layout_principal.addLayout(fila_botones_extra)

        # Alterna el contenido inferior entre matriz centrada y lista
        self.contenedor_inferior = QStackedWidget()

        self.tabla_matriz = QTableWidget(0, 0)
        self.tabla_matriz.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla_matriz.setAlternatingRowColors(True)
        self.tabla_matriz.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tabla_matriz.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.tabla_matriz.horizontalHeader().setDefaultSectionSize(54)
        self.tabla_matriz.verticalHeader().setDefaultSectionSize(32)
        self.tabla_matriz.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )
        self.tabla_matriz.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Interactive
        )

        # Centra la tabla de matriz dentro de un area desplazable
        contenedor_scroll_matriz = QScrollArea()
        contenedor_scroll_matriz.setWidgetResizable(True)
        contenedor_scroll_matriz.setAlignment(Qt.AlignmentFlag.AlignCenter)
        contenedor_scroll_matriz.setWidget(self.tabla_matriz)
        self.contenedor_inferior.addWidget(contenedor_scroll_matriz)

        self.texto_lista = QTextEdit()
        self.texto_lista.setReadOnly(True)
        self.contenedor_inferior.addWidget(self.texto_lista)

        layout_principal.addWidget(self.contenedor_inferior, stretch=3)
        self._actualizar_controles()

    def actualizar(self):
        # Actualiza los combos y limpia estados al cargar una nueva red
        self._detener_temporizador()
        self._pasos = []
        self._indice_paso = -1
        self.lbl_paso.setText("Paso 0 de 0")
        self.lbl_descripcion.setText("")
        self._actualizar_controles()
        self.combo_origen.clear()
        self.combo_destino.clear()

        try:
            nodos = self.servicio.grafo.nodos()
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return

        self.combo_origen.addItems(nodos)
        self.combo_destino.addItems(nodos)
        if len(nodos) >= 2:
            self.combo_destino.setCurrentIndex(1)

        self.lbl_ruta.setText("Ruta mas corta: -")
        self.tabla_pasos.setRowCount(0)
        self._ultimo_recorrido = {}
        self._ultima_ruta = []

        if self.vista is not None and hasattr(self.vista, "limpiar_resaltado"):
            self.vista.limpiar_resaltado()

        self._cargar_datos_matriz()
        self._cargar_datos_lista()
        self.contenedor_inferior.setCurrentIndex(0)

    def _al_ejecutar_bfs(self):
        # Ejecuta BFS y traza paso a paso y actualiza la vista del grafo
        origen = self.combo_origen.currentText()
        destino = self.combo_destino.currentText()
        if not origen:
            return
        self.calculo_iniciado.emit()
        self._detener_temporizador()

        try:
            resultado = self.servicio.bfs(origen, destino if destino else None)
            pasos = self.servicio.traza_bfs(origen)
            pasos_estructura = self.servicio.pasos_bfs(
                origen, destino if destino else None
            )
        except (ErrorGrafo, NodoInexistenteError) as error:
            QMessageBox.warning(self, "Error en BFS", str(error))
            return

        self._ultimo_recorrido = resultado.get("recorrido", {})
        ruta = resultado.get("ruta") or []
        self._ultima_ruta = ruta
        self._pasos = pasos_estructura
        self._indice_paso = -1

        if destino:
            if ruta:
                saltos = len(ruta) - 1
                self.lbl_ruta.setText(
                    f"Ruta mas corta ({saltos} paradas): {' -> '.join(ruta)}"
                )
            else:
                self.lbl_ruta.setText(
                    f"Ruta mas corta: no existe ruta de {origen} a {destino}"
                )
        else:
            self.lbl_ruta.setText("Ruta mas corta: sin destino seleccionado")

        self.tabla_pasos.setRowCount(len(pasos))
        for fila, (num_paso, sale, accion, cola_txt) in enumerate(pasos):
            item_paso = QTableWidgetItem(str(num_paso))
            item_paso.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            item_sale = QTableWidgetItem(str(sale))
            item_sale.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            item_cola = QTableWidgetItem(str(cola_txt))
            item_cola.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            self.tabla_pasos.setItem(fila, 0, item_paso)
            self.tabla_pasos.setItem(fila, 1, item_sale)
            self.tabla_pasos.setItem(fila, 2, QTableWidgetItem(str(accion)))
            self.tabla_pasos.setItem(fila, 3, item_cola)

        self.tabla_pasos.resizeRowsToContents()
        self._ir_a_paso(0)

        if destino:
            if ruta:
                mensaje = (
                    f"BFS ejecutado: ruta de {origen} a {destino} "
                    f"({len(ruta) - 1} saltos, {len(self._pasos)} pasos)"
                )
            else:
                mensaje = (
                    f"BFS ejecutado: no existe ruta de {origen} a {destino} "
                    f"({len(self._pasos)} pasos)"
                )
        else:
            mensaje = f"BFS ejecutado desde {origen}: {len(self._pasos)} pasos"
        anunciar_estado(self, mensaje)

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
            elif hasattr(self.vista, "pintar_recorrido_bfs"):
                self.vista.pintar_recorrido_bfs(
                    self.combo_origen.currentText(),
                    self.combo_destino.currentText() or None,
                    self._ultimo_recorrido,
                    self._ultima_ruta,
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

    def _ajustar_tamano_matriz(self, total_nodos):
        # Calcula un tamano comodo para la matriz y activa scroll si crece mucho
        ancho_celda = 54
        alto_fila = 32
        ancho_cabecera_izq = self.tabla_matriz.verticalHeader().width() or 42
        alto_cabecera_sup = self.tabla_matriz.horizontalHeader().height() or 28

        ancho_total = ancho_cabecera_izq + (total_nodos * ancho_celda) + 4
        alto_total = alto_cabecera_sup + (total_nodos * alto_fila) + 4

        self.tabla_matriz.setMinimumSize(min(ancho_total, 520), min(alto_total, 290))
        self.tabla_matriz.resize(ancho_total, alto_total)

    def _cargar_datos_matriz(self):
        # Llena la tabla de matriz de adyacencia con los nodos de la red
        try:
            nodos, filas = self.servicio.matriz_adyacencia_vista()
            totales_fila, totales_columna, total_general = (
                self.servicio.totales_matriz_adyacencia()
            )
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return

        total = len(nodos)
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
        self.tabla_matriz.setCornerButtonEnabled(True)

        for i in range(total):
            self.tabla_matriz.setRowHeight(i, 32)
            self.tabla_matriz.setColumnWidth(i, 54)

        for i, fila in enumerate(filas):
            for j, valor in enumerate(fila):
                celda = QTableWidgetItem(str(valor))
                celda.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabla_matriz.setItem(i, j, celda)

        self._ajustar_tamano_matriz(total + 1)

    def _cargar_datos_lista(self):
        # Llena el area de lista de adyacencia a partir del origen seleccionado
        origen = self.combo_origen.currentText()
        try:
            texto = self.servicio.lista_adyacencia_vista(inicio=origen)
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return

        self.texto_lista.setPlainText(texto)

    def _mostrar_matriz(self):
        # Actualiza y muestra la matriz de adyacencia en el panel inferior
        self._cargar_datos_matriz()
        self.contenedor_inferior.setCurrentIndex(0)

    def _mostrar_lista(self):
        # Actualiza y muestra la lista de adyacencia en el panel inferior
        self._cargar_datos_lista()
        self.contenedor_inferior.setCurrentIndex(1)