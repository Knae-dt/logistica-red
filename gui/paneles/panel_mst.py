"""Panel de MST: Kruskal/Prim, resumen, trazas paso a paso y vista del grafo."""

from html import escape as _escapar_html

from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QTextDocument
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QStyle,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.errores import ErrorGrafo
from gui.estado import anunciar_estado

COLUMNAS_KRUSKAL = ["Paso", "Arista", "Peso"]
COLUMNAS_PRIM = ["Paso", "Vértice", "Arista"]

_FONDO = QColor("#fbfcfd")
_FONDO_SELECCION = QColor("#e6f4f1")
_LINEA = QColor("#d5dde3")
_VERDE_AZULADO = QColor("#0f766e")
_ROJO = QColor("#c0392b")
_TEXTO = QColor("#1f2d33")
_TENUE = QColor("#7a8a94")


def _formatear_numero(valor):
    # Máximo 2 decimales, sin ceros sobrantes
    texto = f"{valor:.2f}".rstrip("0").rstrip(".")
    return "0" if texto in ("", "-0") else texto


def _texto_arista(arista):
    u, v, peso = arista
    return f"{u}-{v} = {_formatear_numero(peso)}"


def _crear_tabla(columnas):
    tabla = QTableWidget(0, len(columnas))
    tabla.setHorizontalHeaderLabels(columnas)
    tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    tabla.verticalHeader().setVisible(False)
    tabla.setAlternatingRowColors(False)
    tabla.setShowGrid(False)
    tabla.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    tabla.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
    return tabla


class _DelegadoPrim(QStyledItemDelegate):
    """Pinta celdas HTML de la tabla Prim con QTextDocument y el óvalo elegido."""

    PAD_X = 8
    PAD_Y = 5

    def _documento(self, html, ancho, fuente):
        doc = QTextDocument()
        doc.setDocumentMargin(0)
        doc.setDefaultFont(fuente)
        doc.setTextWidth(max(10, ancho))
        doc.setHtml(html)
        return doc

    def sizeHint(self, option, index):
        html = index.data(Qt.ItemDataRole.DisplayRole) or ""
        ancho = option.rect.width() if option.rect.width() > 0 else 180
        doc = self._documento(html, ancho - 2 * self.PAD_X, option.font)
        alto = int(doc.size().height() + 2 * self.PAD_Y + 2)
        return QSize(ancho, max(28, alto))

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

        seleccionada = bool(option.state & QStyle.StateFlag.State_Selected)
        painter.fillRect(option.rect, _FONDO_SELECCION if seleccionada else _FONDO)

        # Línea horizontal que separa cada paso
        painter.setPen(QPen(_LINEA, 1))
        painter.drawLine(
            option.rect.left(), option.rect.bottom(),
            option.rect.right(), option.rect.bottom(),
        )

        html = index.data(Qt.ItemDataRole.DisplayRole) or ""
        contenido = option.rect.adjusted(
            self.PAD_X, self.PAD_Y, -self.PAD_X, -self.PAD_Y
        )
        ancho = max(10, contenido.width())
        alto = max(10, contenido.height())
        doc = self._documento(html, ancho, option.font)

        # Óvalo verde azulado alrededor de la candidata elegida (columna Vértice)
        elegida = index.data(Qt.ItemDataRole.UserRole)
        if index.column() == 1 and isinstance(elegida, int) and elegida >= 0:
            bloque = doc.findBlockByNumber(elegida)
            if bloque.isValid():
                rect_bloque = doc.documentLayout().blockBoundingRect(bloque)
                layout = bloque.layout()
                if layout is not None and layout.lineCount() > 0:
                    ancho_texto = layout.lineAt(0).naturalTextWidth()
                else:
                    ancho_texto = rect_bloque.width()
                ovalo = QRectF(
                    contenido.left() - 6,
                    contenido.top() + rect_bloque.top() - 1,
                    ancho_texto + 18,
                    rect_bloque.height() + 2,
                )
                painter.setPen(QPen(_VERDE_AZULADO, 1.4))
                painter.setBrush(QColor(15, 118, 110, 28))
                painter.drawEllipse(ovalo)

        painter.setClipRect(option.rect.adjusted(1, 1, -1, -2))
        painter.translate(contenido.topLeft())
        doc.drawContents(painter, QRectF(0, 0, ancho, alto))
        painter.restore()


class _DelegadoLineas(QStyledItemDelegate):
    """Delegate simple para Kruskal: fondo claro y separador por paso."""

    def paint(self, painter, option, index):
        painter.save()
        seleccionada = bool(option.state & QStyle.StateFlag.State_Selected)
        painter.fillRect(option.rect, _FONDO_SELECCION if seleccionada else _FONDO)
        painter.setPen(QPen(_LINEA, 1))
        painter.drawLine(
            option.rect.left(), option.rect.bottom(),
            option.rect.right(), option.rect.bottom(),
        )
        painter.restore()

        opcion = QStyleOptionViewItem(option)
        self.initStyleOption(opcion, index)
        opcion.backgroundBrush = QBrush(Qt.BrushStyle.NoBrush)
        estado = opcion.state
        estado &= ~QStyle.StateFlag.State_Selected
        estado &= ~QStyle.StateFlag.State_HasFocus
        opcion.state = estado
        super().paint(painter, opcion, index)


def _html_paso(paso):
    if paso == "Total":
        return '<p align="center" style="margin:0; font-weight:700;">Total</p>'
    return f'<p align="center" style="margin:0;">{_escapar_html(str(paso))}</p>'


def _html_candidatas(fila):
    """HTML de candidatas y el índice de la candidata elegida (o -1)."""
    candidatas = fila.get("candidatas") or []
    if not candidatas:
        return f'<p style="margin:0; color:{_TEXTO.name()};">—</p>', -1

    marcadas = fila.get("marcadas") or []
    elegida = fila.get("arista")
    partes = []
    indice_elegida = -1
    for i, candidata in enumerate(candidatas):
        texto = _escapar_html(_texto_arista(candidata))
        if candidata in marcadas:
            partes.append(
                '<p style="margin:0; margin-top:0px; margin-bottom:0px; '
                f'color:{_ROJO.name()}; text-decoration: line-through;">'
                f'✗ {texto}</p>'
            )
        elif elegida is not None and candidata == elegida:
            indice_elegida = i
            partes.append(
                '<p style="margin:0; margin-top:0px; margin-bottom:0px; '
                f'color:{_VERDE_AZULADO.name()}; font-weight:600;">'
                f'{texto}</p>'
            )
        else:
            partes.append(
                '<p style="margin:0; margin-top:0px; margin-bottom:0px; '
                f'color:{_TEXTO.name()};">{texto}</p>'
            )
    return "".join(partes), indice_elegida


def _html_arista(fila):
    if fila.get("paso") == "Total":
        return (
            '<p style="margin:0; font-weight:700;">'
            f'{_escapar_html(str(fila.get("nota", "")))}</p>'
        )

    arista = fila.get("arista")
    if arista is None:
        nota = _escapar_html(str(fila.get("nota", "")))
        return f'<p style="margin:0; color:{_TEXTO.name()};">{nota}</p>'

    return (
        '<p style="margin:0; margin-bottom:0px; '
        f'color:{_VERDE_AZULADO.name()}; font-weight:600;">'
        f'{_escapar_html(_texto_arista(arista))}</p>'
    )


class PanelMst(QWidget):
    def __init__(self, servicio, vista=None, parent=None):
        super().__init__(parent)
        self.servicio = servicio
        self.vista = vista
        self._resultado = None
        self._filas_prim = []
        self._ultimas_aristas_vista = []
        self._ultimas_rechazadas_vista = []

        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(10, 10, 10, 10)
        layout_principal.setSpacing(8)

        grupo_controles = QGroupBox("MST (Kruskal / Prim)")
        layout_controles = QVBoxLayout(grupo_controles)
        layout_controles.setContentsMargins(10, 10, 10, 10)
        layout_controles.setSpacing(6)

        # Controles: algoritmo, origen y red troncal
        fila_controles = QHBoxLayout()
        fila_controles.addWidget(QLabel("Algoritmo:"))
        self.combo_algoritmo = QComboBox()
        self.combo_algoritmo.addItem("Kruskal", "kruskal")
        self.combo_algoritmo.addItem("Prim", "prim")
        self.combo_algoritmo.setToolTip("Algoritmo para calcular el árbol de expansión mínima")
        fila_controles.addWidget(self.combo_algoritmo)

        fila_controles.addWidget(QLabel("Origen:"))
        self.combo_origen = QComboBox()
        self.combo_origen.setToolTip("Nodo de inicio para el algoritmo de Prim")
        self.combo_origen.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed
        )
        fila_controles.addWidget(self.combo_origen, stretch=1)
        layout_controles.addLayout(fila_controles)

        self.chk_troncal = QCheckBox("Solo bodegas y centros (red troncal)")
        self.chk_troncal.setChecked(True)
        self.chk_troncal.setToolTip("Considerar solo nodos de tipo bodega y centro")
        layout_controles.addWidget(self.chk_troncal)

        self.chk_ocultar_mst = QCheckBox("Ocultar aristas fuera del MST")
        self.chk_ocultar_mst.setToolTip("Ocultar en la vista las aristas que no son del MST")
        layout_controles.addWidget(self.chk_ocultar_mst)

        fila_ejecutar = QHBoxLayout()
        fila_ejecutar.addStretch(1)
        self.btn_calcular = QPushButton("Calcular MST")
        self.btn_calcular.setMinimumWidth(260)
        self.btn_calcular.setMinimumHeight(34)
        self.btn_calcular.setProperty("boton", "primario")
        self.btn_calcular.setToolTip("Calcular el árbol de expansión mínima")
        fila_ejecutar.addWidget(self.btn_calcular)
        fila_ejecutar.addStretch(1)
        layout_controles.addLayout(fila_ejecutar)
        layout_principal.addWidget(grupo_controles)

        self.lbl_resumen = QLabel("Costo total: -")
        self.lbl_resumen.setWordWrap(True)
        self.lbl_resumen.setProperty("rol", "resumen")
        layout_principal.addWidget(self.lbl_resumen)

        # Tablas de traza (Kruskal y Prim)
        self.tabla_kruskal = _crear_tabla(COLUMNAS_KRUSKAL)
        self.tabla_kruskal.setItemDelegate(_DelegadoLineas(self.tabla_kruskal))
        cabecera_k = self.tabla_kruskal.horizontalHeader()
        cabecera_k.setMinimumSectionSize(60)
        cabecera_k.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        cabecera_k.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        cabecera_k.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tabla_kruskal.setColumnWidth(0, 70)
        self.tabla_kruskal.setColumnWidth(2, 90)

        self.tabla_prim = _crear_tabla(COLUMNAS_PRIM)
        self.tabla_prim.setItemDelegate(_DelegadoPrim(self.tabla_prim))
        cabecera_p = self.tabla_prim.horizontalHeader()
        cabecera_p.setMinimumSectionSize(50)
        cabecera_p.setSectionResizeMode(0, QHeaderView.ResizeMode.Fixed)
        cabecera_p.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        cabecera_p.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.tabla_prim.setColumnWidth(0, 62)

        self.pila_tablas = QStackedWidget()
        self.pila_tablas.addWidget(self.tabla_kruskal)
        self.pila_tablas.addWidget(self.tabla_prim)
        layout_principal.addWidget(self.pila_tablas, stretch=1)

        # Señales
        self.combo_algoritmo.currentIndexChanged.connect(self._al_cambiar_algoritmo)
        self.chk_troncal.stateChanged.connect(self._cargar_origenes)
        self.chk_ocultar_mst.stateChanged.connect(self._al_cambiar_ocultar_mst)
        self.btn_calcular.clicked.connect(self._calcular_mst)
        self.tabla_kruskal.cellClicked.connect(self._al_clic_kruskal)
        self.tabla_prim.cellClicked.connect(self._al_clic_prim)
        cabecera_p.sectionResized.connect(self._al_redimensionar_columnas_prim)
        self._al_cambiar_algoritmo()

    # ---------- Ciclo de vida y controles ----------
    def actualizar(self):
        # Se llama al cargar una red nueva: limpia resultados y recarga orígenes
        self.combo_origen.clear()
        self._limpiar_resultado()

        try:
            self.servicio.grafo
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Aviso de red", str(error))
            return
        self._cargar_origenes()

    def _al_cambiar_algoritmo(self):
        es_prim = self.combo_algoritmo.currentData() == "prim"
        self.combo_origen.setEnabled(es_prim)
        if hasattr(self, "pila_tablas"):
            self.pila_tablas.setCurrentIndex(1 if es_prim else 0)

    def _cargar_origenes(self):
        actual = self.combo_origen.currentText()
        self.combo_origen.clear()
        try:
            g = self.servicio.grafo
        except ErrorGrafo:
            return
        solo_troncal = self.chk_troncal.isChecked()
        for nodo in g.nodos():
            tipo = g.info_nodo(nodo)["tipo"]
            if solo_troncal and tipo not in ("bodega", "centro"):
                continue
            self.combo_origen.addItem(nodo)
        indice = self.combo_origen.findText(actual)
        if indice >= 0:
            self.combo_origen.setCurrentIndex(indice)

    # ---------- Cálculo ----------
    def _limpiar_resultado(self):
        self._resultado = None
        self._filas_prim = []
        self._ultimas_aristas_vista = []
        self._ultimas_rechazadas_vista = []
        self.tabla_kruskal.setRowCount(0)
        self.tabla_prim.setRowCount(0)
        self.lbl_resumen.setText("Costo total: -")
        if self.vista is not None and hasattr(self.vista, "limpiar_resaltado"):
            self.vista.limpiar_resaltado()

    def _confirmar_red_dirigida(self):
        caja = QMessageBox(self)
        caja.setIcon(QMessageBox.Icon.Warning)
        caja.setWindowTitle("Red dirigida")
        caja.setText(
            "La red es dirigida y Kruskal/Prim solo se definen para grafos no "
            "dirigidos. ¿Continuar tratándola como no dirigida (menor costo si "
            "hay ida y vuelta)?"
        )
        btn_continuar = caja.addButton(
            "Continuar", QMessageBox.ButtonRole.AcceptRole
        )
        btn_cancelar = caja.addButton(
            "Cancelar", QMessageBox.ButtonRole.RejectRole
        )
        caja.setDefaultButton(btn_cancelar)
        caja.setEscapeButton(btn_cancelar)
        caja.exec()
        return caja.clickedButton() is btn_continuar

    def _calcular_mst(self):
        try:
            dirigida = self.servicio.es_dirigida()
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Error en MST", str(error))
            return
        if dirigida and not self._confirmar_red_dirigida():
            self._limpiar_resultado()
            return

        algoritmo = self.combo_algoritmo.currentData()
        origen = self.combo_origen.currentText() if algoritmo == "prim" else None
        solo_troncal = self.chk_troncal.isChecked()
        try:
            resultado = self.servicio.mst(
                algoritmo, origen or None, solo_troncal
            )
            traza = self.servicio.traza_mst(
                algoritmo, origen or None, solo_troncal
            )
        except ErrorGrafo as error:
            QMessageBox.warning(self, "Error en MST", str(error))
            return

        self._resultado = resultado
        self._mostrar_resumen(resultado)
        if algoritmo == "kruskal":
            self._llenar_kruskal(traza)
            self.pila_tablas.setCurrentIndex(0)
        else:
            self._filas_prim = traza
            self._llenar_prim(traza)
            self.pila_tablas.setCurrentIndex(1)
        self._actualizar_vista_completa()

        anunciar_estado(
            self,
            f"MST {self.combo_algoritmo.currentText()}: costo total "
            f"{_formatear_numero(resultado['costo_total'])}, "
            f"{len(resultado['aristas'])} aristas, "
            f"{resultado['componentes']} componentes",
        )

    def _mostrar_resumen(self, resultado):
        lineas = [
            f"Costo total: {_formatear_numero(resultado['costo_total'])}",
            f"Aristas: {len(resultado['aristas'])}",
            f"Componentes: {resultado['componentes']}",
        ]
        if resultado["componentes"] > 1:
            lineas.append("Bosque de expansión: la red no es conexa")
        if resultado.get("coinciden") is True:
            lineas.append(
                "✔ Kruskal y Prim coinciden: "
                f"{_formatear_numero(resultado['costo_total'])}"
            )
        self.lbl_resumen.setText("\n".join(lineas))

    # ---------- Tablas ----------
    def _llenar_kruskal(self, filas):
        self.tabla_kruskal.setRowCount(len(filas))
        for i, (paso, arista, peso) in enumerate(filas):
            es_total = paso == "Total"
            valores = [str(paso), str(arista), _formatear_numero(peso)]
            for j, valor in enumerate(valores):
                item = QTableWidgetItem(valor)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if es_total:
                    fuente = item.font()
                    fuente.setBold(True)
                    item.setFont(fuente)
                self.tabla_kruskal.setItem(i, j, item)
        self.tabla_kruskal.resizeRowsToContents()

    def _llenar_prim(self, filas):
        # La fila "— árbol completo" no se muestra: tras el último paso con
        # arista elegida va directamente Total. La nota de red desconexa sí queda.
        self._filas_prim = [
            fila for fila in filas
            if fila.get("nota") != "— árbol completo"
        ]
        self.tabla_prim.setRowCount(len(self._filas_prim))
        for i, fila in enumerate(self._filas_prim):
            html_candidatas, indice_elegida = _html_candidatas(fila)
            item_paso = QTableWidgetItem(_html_paso(fila["paso"]))
            item_vertice = QTableWidgetItem(html_candidatas)
            item_vertice.setData(Qt.ItemDataRole.UserRole, indice_elegida)
            item_arista = QTableWidgetItem(_html_arista(fila))
            self.tabla_prim.setItem(i, 0, item_paso)
            self.tabla_prim.setItem(i, 1, item_vertice)
            self.tabla_prim.setItem(i, 2, item_arista)
        self._ajustar_altos_prim()

    def _alto_html(self, html, ancho, fuente):
        doc = QTextDocument()
        doc.setDocumentMargin(0)
        doc.setDefaultFont(fuente)
        doc.setTextWidth(max(10, ancho))
        doc.setHtml(html)
        return doc.size().height()

    def _ajustar_altos_prim(self):
        if not self._filas_prim:
            return
        anchos = [self.tabla_prim.columnWidth(c) for c in range(3)]
        fuente = self.tabla_prim.font()
        for fila in range(self.tabla_prim.rowCount()):
            alto = 0.0
            for columna in range(3):
                item = self.tabla_prim.item(fila, columna)
                html = item.text() if item is not None else ""
                ancho = max(10, anchos[columna] - 2 * _DelegadoPrim.PAD_X)
                alto = max(alto, self._alto_html(html, ancho, fuente))
            self.tabla_prim.setRowHeight(
                fila, max(28, int(alto + 2 * _DelegadoPrim.PAD_Y + 2))
            )

    def _al_redimensionar_columnas_prim(self, *_):
        self._ajustar_altos_prim()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._ajustar_altos_prim()

    # ---------- Vista del grafo ----------
    def _pintar_en_vista(self, aristas, rechazadas=None):
        aristas = list(aristas or [])
        rechazadas = list(rechazadas or [])
        self._ultimas_aristas_vista = aristas
        self._ultimas_rechazadas_vista = rechazadas
        if self.vista is None:
            return
        if hasattr(self.vista, "limpiar_resaltado"):
            self.vista.limpiar_resaltado()
        if hasattr(self.vista, "pintar_mst"):
            self.vista.pintar_mst(
                aristas,
                rechazadas,
                ocultar_resto=self.chk_ocultar_mst.isChecked(),
            )
        elif hasattr(self.vista, "resaltar_aristas"):
            self.vista.resaltar_aristas(aristas)

    def _actualizar_vista_completa(self):
        if self._resultado is None:
            return
        self._pintar_en_vista(
            self._resultado["aristas"], self._resultado["rechazadas"]
        )

    def _al_cambiar_ocultar_mst(self, *_):
        if self.vista is None or self._resultado is None:
            return
        self._pintar_en_vista(
            self._ultimas_aristas_vista, self._ultimas_rechazadas_vista
        )

    def _pintar_estado(self, aristas):
        if self.vista is None:
            return
        self._pintar_en_vista(aristas, [])

    def _al_clic_kruskal(self, fila, _columna):
        if self._resultado is None:
            return
        arbol = self._resultado["aristas"]
        parcial = list(arbol[: fila + 1]) if fila < len(arbol) else list(arbol)
        self._pintar_estado(parcial)

    def _al_clic_prim(self, fila, _columna):
        if not self._filas_prim:
            return
        parcial = []
        for paso in self._filas_prim[: fila + 1]:
            if paso.get("arista") is not None:
                parcial.append(paso["arista"])
        if fila >= len(self._filas_prim) - 1 and self._resultado is not None:
            parcial = list(self._resultado["aristas"])
        self._pintar_estado(parcial)
