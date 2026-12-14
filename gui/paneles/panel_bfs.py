"""Panel de recorrido BFS, matriz de adyacencia y lista de adyacencia."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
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


class PanelBfs(QWidget):
    def __init__(self, servicio, vista=None, parent=None):
        super().__init__(parent)
        self.servicio = servicio
        self.vista = vista
        self._ultimo_recorrido = {}
        self._ultima_ruta = []

        layout_principal = QVBoxLayout(self)

        # Ubica origen y destino ocupando todo el ancho disponible
        fila_nodos = QHBoxLayout()
        fila_nodos.addWidget(QLabel("Origen:"))
        self.combo_origen = QComboBox()
        self.combo_origen.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        fila_nodos.addWidget(self.combo_origen, stretch=1)

        fila_nodos.addWidget(QLabel("Destino:"))
        self.combo_destino = QComboBox()
        self.combo_destino.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        fila_nodos.addWidget(self.combo_destino, stretch=1)
        layout_principal.addLayout(fila_nodos)

        # Centra el boton principal para ejecutar el recorrido BFS
        fila_ejecutar = QHBoxLayout()
        fila_ejecutar.addStretch(1)
        self.btn_ejecutar = QPushButton("Ejecutar recorrido BFS")
        self.btn_ejecutar.setMinimumWidth(260)
        self.btn_ejecutar.setMinimumHeight(34)
        self.btn_ejecutar.clicked.connect(self._al_ejecutar_bfs)
        fila_ejecutar.addWidget(self.btn_ejecutar)
        fila_ejecutar.addStretch(1)
        layout_principal.addLayout(fila_ejecutar)

        # Muestra la ruta mas corta encontrada en saltos
        self.lbl_ruta = QLabel("Ruta mas corta: -")
        self.lbl_ruta.setWordWrap(True)
        layout_principal.addWidget(self.lbl_ruta)

        # Crea la tabla de traza paso a paso con barras de desplazamiento
        self.tabla_pasos = QTableWidget(0, 4)
        self.tabla_pasos.setHorizontalHeaderLabels(
            ["Paso", "Sale", "Accion vecinos", "Cola FIFO"]
        )
        self.tabla_pasos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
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
        self.btn_ver_matriz.clicked.connect(self._mostrar_matriz)
        fila_botones_extra.addWidget(self.btn_ver_matriz)

        self.btn_ver_lista = QPushButton("Visualizar lista adyacencia")
        self.btn_ver_lista.setMinimumWidth(210)
        self.btn_ver_lista.clicked.connect(self._mostrar_lista)
        fila_botones_extra.addWidget(self.btn_ver_lista)
        fila_botones_extra.addStretch(1)
        layout_principal.addLayout(fila_botones_extra)

        # Alterna el contenido inferior entre matriz centrada y lista
        self.contenedor_inferior = QStackedWidget()

        self.tabla_matriz = QTableWidget(0, 0)
        self.tabla_matriz.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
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

    def actualizar(self):
        # Actualiza los combos y limpia estados al cargar una nueva red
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

        try:
            resultado = self.servicio.bfs(origen, destino if destino else None)
            pasos = self.servicio.traza_bfs(origen)
        except (ErrorGrafo, NodoInexistenteError) as error:
            QMessageBox.warning(self, "Error en BFS", str(error))
            return

        self._ultimo_recorrido = resultado.get("recorrido", {})
        ruta = resultado.get("ruta") or []
        self._ultima_ruta = ruta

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
        self._actualizar_vista_companero(origen, destino, ruta, self._ultimo_recorrido)

    def _actualizar_vista_companero(self, origen, destino, ruta, recorrido):
        # Envia la ruta a la vista actual y deja el gancho para el companero
        if self.vista is None:
            return

        if ruta and hasattr(self.vista, "resaltar_ruta"):
            self.vista.resaltar_ruta(ruta)
        elif hasattr(self.vista, "limpiar_resaltado"):
            self.vista.limpiar_resaltado()

        # Espacio reservado para que el companero conecte su pintado de nodos en el grafo
        if hasattr(self.vista, "pintar_recorrido_bfs"):
            self.vista.pintar_recorrido_bfs(origen, destino, recorrido, ruta)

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
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return

        total = len(nodos)
        self.tabla_matriz.setRowCount(total)
        self.tabla_matriz.setColumnCount(total)
        self.tabla_matriz.setHorizontalHeaderLabels(nodos)
        self.tabla_matriz.setVerticalHeaderLabels(nodos)
        self.tabla_matriz.setCornerButtonEnabled(True)

        for i in range(total):
            self.tabla_matriz.setRowHeight(i, 32)
            self.tabla_matriz.setColumnWidth(i, 54)

        for i, fila in enumerate(filas):
            for j, valor in enumerate(fila):
                celda = QTableWidgetItem(str(valor))
                celda.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabla_matriz.setItem(i, j, celda)

        self._ajustar_tamano_matriz(total)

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