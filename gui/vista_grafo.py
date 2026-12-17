"""Vista interactiva del grafo con PySide6 (QGraphicsView/QGraphicsScene)."""

import math

from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QPainter,
    QPainterPath,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGraphicsItem,
    QGraphicsScene,
    QGraphicsView,
    QHBoxLayout,
    QLabel,
    QPushButton,
)

from core.layout import calcular_posiciones

_FONDO = QColor("#f7f9fb")
_CUADRICULA = QColor("#E7ECF2")
_TEXTO = QColor("#1f2d33")
_RADIO_NODO = 22.0
_UMBRAL_RAPIDO = 300

_COLORES_TIPO = {
    "bodega": QColor("#1f4e79"),
    "centro": QColor("#d97706"),
    "punto_entrega": QColor("#2e7d32"),
}
_COLOR_DESCONOCIDO = QColor("#607d8b")

_COLORES_PASO = {
    "blanco": (QColor("#FFFFFF"), QColor("#334155")),
    "gris": (QColor("#9CA3AF"), QColor("#4B5563")),
    "negro": (QColor("#111827"), QColor("#111827")),
}
_COLOR_ACTUAL_PASO = QColor("#F59E0B")
_COLOR_INSIGNIA_BORDE = QColor("#2563EB")
_COLOR_INSIGNIA_TEXTO = QColor("#111827")
_COLOR_ARISTA_ARBOL = QColor("#2563EB")
_COLOR_ARISTA_RUTA_PASO = QColor("#DC2626")
_COLOR_ARISTA_BASE_PASO = QColor("#D1D5DB")

_LEYENDA_TIPOS = (
    "<span style='color:#1f4e79'>■</span> Bodega &nbsp; "
    "<span style='color:#d97706'>◆</span> Centro &nbsp; "
    "<span style='color:#2e7d32'>●</span> Punto de entrega"
)
_LEYENDA_PASOS = (
    "<span style='color:#334155'>□</span> Blanco &nbsp; "
    "<span style='color:#9CA3AF'>■</span> Gris &nbsp; "
    "<span style='color:#111827'>■</span> Negro &nbsp; "
    "<span style='color:#F59E0B'>◯</span> Actual &nbsp; "
    "<span style='color:#2563EB'>━</span> Árbol &nbsp; "
    "<span style='color:#DC2626'>━</span> Ruta"
)


def _formatear_numero(valor):
    try:
        texto = f"{float(valor):.2f}".rstrip("0").rstrip(".")
        return "0" if texto in ("", "-0") else texto
    except (TypeError, ValueError):
        return str(valor)


def _clave_par(u, v):
    return (u, v) if str(u) <= str(v) else (v, u)


def _numeros_iguales(a, b):
    try:
        return abs(float(a) - float(b)) <= 1e-9
    except (TypeError, ValueError):
        return a == b


def _estado_texto(activa):
    return "activa" if activa else "inactiva"


def _tooltip_dirigida(origen, destino, costo, capacidad, activa):
    return (
        f"Origen: {origen}\n"
        f"Destino: {destino}\n"
        f"Costo: {_formatear_numero(costo)}\n"
        f"Capacidad: {_formatear_numero(capacidad)}\n"
        f"Estado: {_estado_texto(activa)}"
    )


def _tooltip_simetrica(u, v, costo, capacidad, activa):
    return (
        f"{u} <-> {v}\n"
        f"Origen: {u}\n"
        f"Destino: {v}\n"
        f"Costo: {_formatear_numero(costo)}\n"
        f"Capacidad: {_formatear_numero(capacidad)}\n"
        f"Estado: {_estado_texto(activa)}"
    )


def _son_simetricas(a, b):
    return (
        bool(a[4]) == bool(b[4])
        and _numeros_iguales(a[2], b[2])
        and _numeros_iguales(a[3], b[3])
    )


def _color_nivel(nivel, max_nivel):
    proporcion = 0.0 if max_nivel <= 0 else max(0.0, min(1.0, nivel / max_nivel))
    inicio = (219, 234, 254)
    fin = (37, 99, 235)
    return QColor(
        int(inicio[0] + (fin[0] - inicio[0]) * proporcion),
        int(inicio[1] + (fin[1] - inicio[1]) * proporcion),
        int(inicio[2] + (fin[2] - inicio[2]) * proporcion),
    )


class _NodoItem(QGraphicsItem):
    """Nodo movible con forma por tipo, etiqueta, insignia y marcas."""

    def __init__(self, nodo_id, info, grado):
        super().__init__()
        self.nodo_id = nodo_id
        self.info = dict(info)
        self.tipo = str(info.get("tipo", "")).lower()
        self.grado = grado
        self.aristas = []

        self._ancho_etiqueta = max(
            56.0,
            QFontMetricsF(QFont("Sans Serif", 9, QFont.Weight.Bold)).horizontalAdvance(
                str(nodo_id)
            )
            + 12.0,
        )
        self.reiniciar_estado()
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setZValue(10)
        self.setToolTip(
            f"{nodo_id}\n"
            f"Nombre: {info.get('nombre', nodo_id)}\n"
            f"Tipo: {self.tipo or 'desconocido'}\n"
            f"Grado: {grado}"
        )

    def reiniciar_estado(self):
        self.color_nivel = None
        self.insignia = None
        self.atenuado = False
        self.resaltado = False
        self.en_ruta = False
        self.marca_origen = False
        self.marca_destino = False
        self.estado_paso = None
        self.actual_paso = False
        self.insignia_paso = False
        self.ruta_paso = False
        self.update()

    def _path_forma(self):
        r = _RADIO_NODO
        path = QPainterPath()
        if self.tipo == "bodega":
            lado = r * 1.64
            path.addRect(QRectF(-lado / 2.0, -lado / 2.0, lado, lado))
        elif self.tipo == "centro":
            path.addPolygon(
                QPolygonF(
                    [
                        QPointF(0, -r * 1.04),
                        QPointF(r * 1.04, 0),
                        QPointF(0, r * 1.04),
                        QPointF(-r * 1.04, 0),
                    ]
                )
            )
            path.closeSubpath()
        else:
            path.addEllipse(QPointF(0, 0), r, r)
        return path

    def boundingRect(self):
        ancho = max(2 * _RADIO_NODO + 24.0, self._ancho_etiqueta)
        return QRectF(-ancho / 2.0, -_RADIO_NODO - 16.0, ancho, 2 * _RADIO_NODO + 44.0)

    def shape(self):
        return self._path_forma()

    def paint(self, painter, option, widget=None):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self.atenuado:
            painter.setOpacity(0.32)

        path = self._path_forma()
        if self.estado_paso in _COLORES_PASO:
            relleno, borde = _COLORES_PASO[self.estado_paso]
            relleno, borde = QColor(relleno), QColor(borde)
            grosor = 2.2
        else:
            relleno = (
                QColor(self.color_nivel)
                if self.color_nivel is not None
                else QColor(_COLORES_TIPO.get(self.tipo, _COLOR_DESCONOCIDO))
            )
            borde = relleno.darker(145)
            grosor = 2.0
        if self.ruta_paso:
            borde = QColor(_COLOR_ARISTA_RUTA_PASO)
            grosor = 3.4
        elif self.en_ruta or self.resaltado:
            borde = QColor("#f59e0b")
            grosor = 3.2
        painter.setBrush(QBrush(relleno))
        painter.setPen(QPen(borde, grosor))
        painter.drawPath(path)

        r = _RADIO_NODO
        if self.marca_origen:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#1565c0"), 3.0))
            painter.drawEllipse(QPointF(0, 0), r + 5.5, r + 5.5)
        if self.marca_destino:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor("#c62828"), 3.0))
            painter.drawEllipse(QPointF(0, 0), r + 5.5, r + 5.5)
        if self.actual_paso:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(_COLOR_ACTUAL_PASO), 3.6))
            painter.drawEllipse(QPointF(0, 0), r + 6.0, r + 6.0)

        painter.setPen(_TEXTO)
        painter.setFont(QFont("Sans Serif", 9, QFont.Weight.Bold))
        painter.drawText(
            QRectF(-self._ancho_etiqueta / 2.0, r + 3.0, self._ancho_etiqueta, 18.0),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            str(self.nodo_id),
        )

        if self.insignia is not None:
            cx, cy, rb = r * 0.78, -r * 0.78, 10.0
            texto = str(self.insignia)
            fuente = QFont("Sans Serif", 7, QFont.Weight.Bold)
            ancho_badge = max(
                2 * rb, QFontMetricsF(fuente).horizontalAdvance(texto) + 8.0
            )
            rect_badge = QRectF(
                cx - ancho_badge / 2.0, cy - rb, ancho_badge, 2 * rb
            )
            if self.insignia_paso:
                painter.setBrush(QBrush(QColor("#FFFFFF")))
                painter.setPen(QPen(QColor(_COLOR_INSIGNIA_BORDE), 1.4))
            else:
                painter.setBrush(QBrush(QColor("#1f2937")))
                painter.setPen(QPen(QColor("#ffffff"), 1.2))
            painter.drawRoundedRect(rect_badge, rb, rb)
            painter.setPen(
                QColor(_COLOR_INSIGNIA_TEXTO)
                if self.insignia_paso
                else QColor("#ffffff")
            )
            painter.setFont(fuente)
            painter.drawText(rect_badge, Qt.AlignmentFlag.AlignCenter, texto)

        marca = "O" if self.marca_origen else ("D" if self.marca_destino else None)
        if marca:
            cx, cy, rb = -r * 0.78, -r * 0.78, 9.0
            color = QColor("#1565c0") if marca == "O" else QColor("#c62828")
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(QColor("#ffffff"), 1.1))
            painter.drawEllipse(QPointF(cx, cy), rb, rb)
            painter.setPen(QColor("#ffffff"))
            painter.setFont(QFont("Sans Serif", 7, QFont.Weight.Bold))
            painter.drawText(
                QRectF(cx - rb, cy - rb, 2 * rb, 2 * rb),
                Qt.AlignmentFlag.AlignCenter,
                marca,
            )
        painter.restore()

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for arista in self.aristas:
                arista.actualizar_geometria()
        return super().itemChange(change, value)


class _AristaItem(QGraphicsItem):
    """Arista dirigida con flecha, etiquetas y estilos de resaltado."""

    def __init__(
        self,
        origen_item,
        destino_item,
        origen_id,
        destino_id,
        costo,
        capacidad,
        activa,
        curva,
        simetrica=False,
        sin_flechas=False,
        tooltip=None,
    ):
        super().__init__()
        self.origen_item = origen_item
        self.destino_item = destino_item
        self.origen_id = origen_id
        self.destino_id = destino_id
        self.costo = costo
        self.capacidad = capacidad
        self.activa = bool(activa)
        self.curva = float(curva)
        self.simetrica = bool(simetrica)
        self.clave = _clave_par(origen_id, destino_id)

        self._estilo = "base"
        self._mostrar_costos = True
        self._mostrar_capacidades = False
        self._mostrar_inactivas = True
        self._puede_flecha = not self.simetrica and not bool(sin_flechas)
        self._mostrar_flechas = self._puede_flecha
        self._path = QPainterPath()
        self._bounds = QRectF()
        self._arrow = QPolygonF()
        self._label_rect = QRectF()
        self._label_lineas = []
        self._fuente_etiqueta = QFont("Sans Serif", 8)
        if tooltip is None:
            if self.simetrica:
                tooltip = _tooltip_simetrica(
                    self.clave[0],
                    self.clave[1],
                    costo,
                    capacidad,
                    self.activa,
                )
            else:
                tooltip = _tooltip_dirigida(
                    origen_id, destino_id, costo, capacidad, self.activa
                )
        self.setToolTip(tooltip)
        self.setZValue(1)
        self.actualizar_geometria()

    def _lineas_texto(self):
        lineas = []
        if self._mostrar_costos:
            lineas.append(_formatear_numero(self.costo))
        if self._mostrar_capacidades:
            lineas.append(f"cap {_formatear_numero(self.capacidad)}")
        return lineas

    def actualizar_geometria(self):
        self.prepareGeometryChange()
        p0 = self.origen_item.pos()
        p1 = self.destino_item.pos()
        dx, dy = p1.x() - p0.x(), p1.y() - p0.y()
        dist = math.hypot(dx, dy)
        if dist < 1e-6:
            self._path = QPainterPath()
            self._bounds = QRectF()
            self._arrow = QPolygonF()
            self._label_rect = QRectF()
            self._label_lineas = []
            return

        ux, uy = dx / dist, dy / dist
        r0 = _RADIO_NODO
        r1 = _RADIO_NODO
        inicio = QPointF(p0.x() + ux * r0, p0.y() + uy * r0)
        fin = QPointF(p1.x() - ux * r1, p1.y() - uy * r1)
        medio = QPointF((inicio.x() + fin.x()) / 2.0, (inicio.y() + fin.y()) / 2.0)
        if abs(self.curva) > 1e-6:
            control = QPointF(medio.x() - uy * self.curva, medio.y() + ux * self.curva)
        else:
            control = medio

        path = QPainterPath(inicio)
        path.quadTo(control, fin)
        self._path = path

        if self._mostrar_flechas:
            adx, ady = fin.x() - control.x(), fin.y() - control.y()
            adist = math.hypot(adx, ady)
            if adist < 1e-6:
                adx, ady, adist = ux, uy, 1.0
            ax, ay = adx / adist, ady / adist
            base = QPointF(fin.x() - ax * 10.0, fin.y() - ay * 10.0)
            px, py = -ay, ax
            self._arrow = QPolygonF(
                [
                    fin,
                    QPointF(base.x() + px * 4.5, base.y() + py * 4.5),
                    QPointF(base.x() - px * 4.5, base.y() - py * 4.5),
                ]
            )
        else:
            self._arrow = QPolygonF()

        self._label_lineas = self._lineas_texto()
        if self._label_lineas:
            fm = QFontMetricsF(self._fuente_etiqueta)
            ancho = max(fm.horizontalAdvance(linea) for linea in self._label_lineas) + 8.0
            alto = fm.lineSpacing() * len(self._label_lineas) + 4.0
            cx = 0.25 * inicio.x() + 0.5 * control.x() + 0.25 * fin.x()
            cy = 0.25 * inicio.y() + 0.5 * control.y() + 0.25 * fin.y()
            self._label_rect = QRectF(cx - ancho / 2.0, cy - alto / 2.0, ancho, alto)
        else:
            self._label_rect = QRectF()

        bounds = path.boundingRect()
        if not self._arrow.isEmpty():
            bounds = bounds.united(self._arrow.boundingRect())
        if self._label_rect.isValid():
            bounds = bounds.united(self._label_rect)
        self._bounds = bounds.adjusted(-12.0, -12.0, 12.0, 12.0)
        self.update()

    def boundingRect(self):
        return self._bounds

    def shape(self):
        return self._path

    def _actualizar_visibilidad(self):
        visible = (
            (self.activa or self._mostrar_inactivas) and self._estilo != "oculta"
        )
        self.setVisible(visible)

    def configurar_visibilidad(
        self, mostrar_costos, mostrar_capacidades, mostrar_inactivas, mostrar_flechas
    ):
        self._mostrar_costos = mostrar_costos
        self._mostrar_capacidades = mostrar_capacidades
        self._mostrar_inactivas = mostrar_inactivas
        self._mostrar_flechas = bool(mostrar_flechas) and self._puede_flecha
        self.actualizar_geometria()
        self._actualizar_visibilidad()

    def aplicar_estilo(self, estilo):
        self._estilo = estilo
        self.setOpacity(0.18 if estilo == "atenuada" else 1.0)
        self._actualizar_visibilidad()
        self.update()

    def paint(self, painter, option, widget=None):
        if self._path.isEmpty() or self._estilo == "oculta":
            return
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        if self._estilo == "mst":
            verde = QPen(
                QColor(76, 175, 80, 145),
                9.0,
                Qt.PenStyle.SolidLine,
                Qt.PenCapStyle.RoundCap,
                Qt.PenJoinStyle.RoundJoin,
            )
            painter.setPen(verde)
            painter.drawPath(self._path)

        estilo = self._estilo
        if estilo == "base":
            if self.activa:
                color, grosor, patron = QColor("#1c1c1c"), 1.3, Qt.PenStyle.SolidLine
            else:
                color, grosor, patron = QColor("#8b949e"), 1.2, Qt.PenStyle.DashLine
        elif estilo == "mst":
            color, grosor, patron = QColor("#111111"), 1.4, Qt.PenStyle.SolidLine
        elif estilo == "ruta":
            color, grosor, patron = QColor("#1565c0"), 3.2, Qt.PenStyle.SolidLine
        elif estilo == "resaltada":
            color, grosor, patron = QColor("#e65100"), 3.0, Qt.PenStyle.SolidLine
        elif estilo == "paso_base":
            color = QColor(_COLOR_ARISTA_BASE_PASO)
            if self.activa:
                grosor, patron = 1.4, Qt.PenStyle.SolidLine
            else:
                grosor, patron = 1.2, Qt.PenStyle.DashLine
        elif estilo == "arbol":
            color, grosor, patron = (
                QColor(_COLOR_ARISTA_ARBOL),
                4.0,
                Qt.PenStyle.SolidLine,
            )
        elif estilo == "ruta_paso":
            color, grosor, patron = (
                QColor(_COLOR_ARISTA_RUTA_PASO),
                4.0,
                Qt.PenStyle.SolidLine,
            )
        elif estilo == "dfs":
            color, grosor, patron = QColor("#6a1b9a"), 3.2, Qt.PenStyle.SolidLine
        elif estilo == "rechazada":
            color, grosor, patron = QColor("#c0392b"), 2.0, Qt.PenStyle.DashLine
        else:
            color, grosor, patron = QColor("#1c1c1c"), 1.2, Qt.PenStyle.SolidLine

        lapiz = QPen(
            color,
            grosor,
            patron,
            Qt.PenCapStyle.RoundCap,
            Qt.PenJoinStyle.RoundJoin,
        )
        painter.setPen(lapiz)
        painter.drawPath(self._path)

        if self._mostrar_flechas and not self._arrow.isEmpty():
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(color, 0.8))
            painter.drawPolygon(self._arrow)
            painter.setBrush(Qt.BrushStyle.NoBrush)

        if self._label_lineas and self._label_rect.isValid():
            painter.setPen(QPen(QColor("#d5dde3"), 0.8))
            painter.setBrush(QBrush(QColor(255, 255, 255, 205)))
            painter.drawRoundedRect(self._label_rect, 3.0, 3.0)
            painter.setPen(_TEXTO)
            painter.setFont(self._fuente_etiqueta)
            fm = QFontMetricsF(self._fuente_etiqueta)
            alto_linea = fm.lineSpacing()
            y = self._label_rect.top() + 2.0
            for linea in self._label_lineas:
                rect_linea = QRectF(
                    self._label_rect.left() + 2.0, y, self._label_rect.width() - 4.0, alto_linea
                )
                painter.drawText(rect_linea, Qt.AlignmentFlag.AlignCenter, linea)
                y += alto_linea
        painter.restore()


class VistaGrafo(QGraphicsView):
    """Vista del grafo con zoom, arrastre, resaltados y exportación PNG."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._grafo = None
        self._nodos_items = {}
        self._aristas_items = []
        self._arista_dir = {}
        self._aristas_por_par = {}
        self._modo_aristas = "automatico"
        self._geometria_modo = None
        self._ultimo_resaltado = None
        self._modo_rapido = False
        self._ajuste_pendiente = False
        self._arrastrando_vista = False
        self._ultimo_pan = None

        self._escena = QGraphicsScene(self)
        self._escena.setBackgroundBrush(QBrush(_FONDO))
        self.setScene(self._escena)
        self.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        self.setBackgroundBrush(QBrush(_FONDO))
        self.setDragMode(QGraphicsView.DragMode.NoDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setMinimumWidth(450)

        self._crear_overlays()
        self._actualizar_mensaje_vacio()
        self._actualizar_acciones()

    # ---------- Overlays ----------
    def _crear_overlays(self):
        self._barra = QFrame(self.viewport())
        self._barra.setObjectName("barraVistaGrafo")
        self._barra.setStyleSheet(
            "#barraVistaGrafo { background: rgba(255,255,255,232); "
            "border: 1px solid #D0D7DE; border-radius: 8px; }"
            "#barraVistaGrafo QPushButton { padding: 3px 10px; "
            "min-height: 18px; font-size: 9pt; }"
            "#barraVistaGrafo QComboBox { padding: 2px 6px; min-height: 18px; }"
            "#barraVistaGrafo QCheckBox { font-size: 9pt; spacing: 4px; }"
        )
        layout = QHBoxLayout(self._barra)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(8)

        layout.addWidget(QLabel("Aristas:"))
        self.combo_aristas = QComboBox()
        self.combo_aristas.addItem("Automático", "automatico")
        self.combo_aristas.addItem("Dirigido", "dirigido")
        self.combo_aristas.addItem("No dirigido", "no_dirigido")
        self.combo_aristas.setToolTip("Forma de dibujar las aristas del grafo")
        layout.addWidget(self.combo_aristas)

        self.chk_costos = QCheckBox("Costos")
        self.chk_costos.setChecked(True)
        self.chk_costos.setToolTip("Mostrar el costo en cada arista")
        self.chk_capacidades = QCheckBox("Capacidades")
        self.chk_capacidades.setToolTip("Mostrar la capacidad en cada arista")
        self.chk_inactivas = QCheckBox("Inactivas")
        self.chk_inactivas.setChecked(True)
        self.chk_inactivas.setToolTip("Mostrar también las aristas inactivas")
        layout.addWidget(self.chk_costos)
        layout.addWidget(self.chk_capacidades)
        layout.addWidget(self.chk_inactivas)
        layout.addStretch(1)

        self.btn_reorganizar = QPushButton("Reorganizar")
        self.btn_reorganizar.setProperty("boton", "compacto")
        self.btn_reorganizar.setToolTip("Recalcular las posiciones de los nodos")
        self.btn_ajustar = QPushButton("Ajustar a ventana")
        self.btn_ajustar.setProperty("boton", "compacto")
        self.btn_ajustar.setToolTip("Ajustar el grafo al tamaño de la vista")
        self.btn_exportar = QPushButton("Exportar PNG")
        self.btn_exportar.setProperty("boton", "compacto")
        self.btn_exportar.setToolTip("Guardar el grafo como imagen PNG")
        layout.addWidget(self.btn_reorganizar)
        layout.addWidget(self.btn_ajustar)
        layout.addWidget(self.btn_exportar)

        self._leyenda = QLabel(_LEYENDA_TIPOS, self.viewport())
        self._leyenda.setTextFormat(Qt.TextFormat.RichText)
        self._leyenda.setStyleSheet(
            "background: rgba(255,255,255,215); border: 1px solid #D0D7DE; "
            "border-radius: 8px; padding: 4px 10px; color: #1B1F24;"
        )
        self._leyenda.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
        )

        self._lbl_mst = QLabel(self.viewport())
        self._lbl_mst.setStyleSheet(
            "background: rgba(255,255,255,240); border: 1px solid #7CB342; "
            "border-radius: 15px; padding: 5px 14px; color: #1B5E20; "
            "font-weight: bold;"
        )
        self._lbl_mst.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
        )
        self._lbl_mst.hide()

        self._lbl_vacio = QLabel("Sin red cargada", self.viewport())
        self._lbl_vacio.setObjectName("mensajeVacio")
        self._lbl_vacio.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl_vacio.setStyleSheet("color: #7a8a94; font-size: 13pt;")
        self._lbl_vacio.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents, True
        )

        self.combo_aristas.currentIndexChanged.connect(self._al_cambiar_modo_aristas)
        self.chk_costos.toggled.connect(self._aplicar_opciones)
        self.chk_capacidades.toggled.connect(self._aplicar_opciones)
        self.chk_inactivas.toggled.connect(self._aplicar_opciones)
        self.btn_reorganizar.clicked.connect(self.reorganizar)
        self.btn_ajustar.clicked.connect(self.ajustar_a_ventana)
        self.btn_exportar.clicked.connect(self._al_exportar_png)
        self._reubicar_overlays()

    def _reubicar_overlays(self):
        vp = self.viewport()
        ancho, alto = vp.width(), vp.height()
        alto_barra = max(30, self._barra.sizeHint().height())
        self._barra.setGeometry(12, 12, max(100, ancho - 24), alto_barra)
        self._barra.show()
        self._barra.raise_()

        self._lbl_mst.adjustSize()
        self._lbl_mst.move(
            max(12, ancho - self._lbl_mst.width() - 16),
            min(alto - 12, 12 + alto_barra + 8),
        )
        if self._lbl_mst.isVisible():
            self._lbl_mst.raise_()

        self._leyenda.adjustSize()
        self._leyenda.move(12, max(12, alto - self._leyenda.height() - 12))
        self._leyenda.raise_()

        self._lbl_vacio.setGeometry(0, max(0, (alto - 48) // 2), ancho, 48)
        self._lbl_vacio.raise_()

    def _actualizar_mensaje_vacio(self):
        sin_red = not self._nodos_items
        if sin_red:
            self._lbl_vacio.setText("Sin red cargada")
            self._lbl_vacio.show()
            self._leyenda.hide()
        else:
            self._lbl_vacio.hide()
            self._leyenda.show()
            self._leyenda.adjustSize()
        self._reubicar_overlays()

    def _actualizar_acciones(self):
        hay_red = bool(self._nodos_items)
        self.btn_reorganizar.setEnabled(hay_red)
        self.btn_ajustar.setEnabled(hay_red)
        self.btn_exportar.setEnabled(hay_red)
        self.combo_aristas.setEnabled(hay_red)
        self.chk_inactivas.setEnabled(hay_red)
        if not hay_red:
            self.chk_costos.setEnabled(False)
            self.chk_capacidades.setEnabled(False)

    # ---------- Dibujo ----------
    def dibujar(self, grafo):
        self._escena.clear()
        self._nodos_items = {}
        self._aristas_items = []
        self._arista_dir = {}
        self._aristas_por_par = {}
        self._geometria_modo = None
        self._ultimo_resaltado = None
        self._grafo = grafo
        self._modo_rapido = False
        self._lbl_mst.hide()
        self._lbl_mst.setText("")

        if grafo is None or grafo.num_nodos() == 0:
            self.resetTransform()
            self._escena.setSceneRect(QRectF(0, 0, 1, 1))
            self._actualizar_mensaje_vacio()
            self._actualizar_acciones()
            return

        nodos = grafo.nodos()
        self._modo_rapido = len(nodos) > _UMBRAL_RAPIDO
        posiciones = calcular_posiciones(grafo, ancho=1000, alto=700)
        aristas = grafo.aristas()

        grados = {n: 0 for n in nodos}
        for origen, destino, *_ in aristas:
            if origen in grados:
                grados[origen] += 1
            if destino in grados:
                grados[destino] += 1

        for nodo in nodos:
            item = _NodoItem(nodo, grafo.info_nodo(nodo), grados.get(nodo, 0))
            x, y = posiciones.get(nodo, (500.0, 350.0))
            item.setPos(float(x), float(y))
            self._escena.addItem(item)
            self._nodos_items[nodo] = item

        for arista in aristas:
            clave = _clave_par(arista[0], arista[1])
            self._aristas_por_par.setdefault(clave, []).append(arista)

        self._reconstruir_aristas(self._modo_aristas)

        rect = self._escena.itemsBoundingRect()
        if rect.isNull():
            rect = QRectF(0, 0, 1000, 700)
        self._escena.setSceneRect(rect.adjusted(-45, -45, 45, 45))

        self._leyenda.setText(_LEYENDA_TIPOS)
        self._preparar_opciones()
        self._actualizar_mensaje_vacio()
        self._actualizar_acciones()
        self.resetTransform()
        self.ajustar_a_ventana()
        self._ajuste_pendiente = True
        QTimer.singleShot(0, self._ajustar_si_pendiente)

    # ---------- Construcción de líneas por modo ----------
    def _construir_specs(self, modo_geometria):
        specs = []
        if modo_geometria == "dirigido":
            for lista in self._aristas_por_par.values():
                dirs = {(a[0], a[1]) for a in lista}
                for origen, destino, costo, capacidad, activa in lista:
                    curva = 34.0 if (destino, origen) in dirs else 0.0
                    specs.append(
                        {
                            "origen": origen,
                            "destino": destino,
                            "costo": costo,
                            "capacidad": capacidad,
                            "activa": bool(activa),
                            "curva": curva,
                            "simetrica": False,
                            "sin_flechas": False,
                            "tooltip": _tooltip_dirigida(
                                origen, destino, costo, capacidad, activa
                            ),
                            "claves": [(origen, destino)],
                        }
                    )
            return specs

        if modo_geometria in ("no_dirigido", "mst"):
            for clave, lista in self._aristas_por_par.items():
                elegida = self._elegir_no_dirigida(lista)
                origen, destino, costo, capacidad, activa = elegida
                simetrica = (
                    len(lista) == 2 and _son_simetricas(lista[0], lista[1])
                )
                if len(lista) == 1 or simetrica:
                    tooltip = _tooltip_dirigida(
                        origen, destino, costo, capacidad, activa
                    )
                    if simetrica:
                        tooltip = _tooltip_simetrica(
                            origen, destino, costo, capacidad, activa
                        )
                else:
                    bloques = [
                        f"{clave[0]} <-> {clave[1]} (dos sentidos)"
                    ]
                    for a in lista:
                        bloques.append(
                            f"{a[0]} -> {a[1]}\n"
                            + _tooltip_dirigida(a[0], a[1], a[2], a[3], a[4])
                        )
                    tooltip = "\n\n".join(bloques)
                specs.append(
                    {
                        "origen": origen,
                        "destino": destino,
                        "costo": costo,
                        "capacidad": capacidad,
                        "activa": bool(activa),
                        "curva": 0.0,
                        "simetrica": simetrica,
                        "sin_flechas": True,
                        "tooltip": tooltip,
                        "claves": [(a[0], a[1]) for a in lista],
                    }
                )
            return specs

        # Automático
        for clave, lista in self._aristas_por_par.items():
            if len(lista) == 2 and _son_simetricas(lista[0], lista[1]):
                origen, destino, costo, capacidad, activa = lista[0]
                specs.append(
                    {
                        "origen": origen,
                        "destino": destino,
                        "costo": costo,
                        "capacidad": capacidad,
                        "activa": bool(activa),
                        "curva": 0.0,
                        "simetrica": True,
                        "sin_flechas": True,
                        "tooltip": _tooltip_simetrica(
                            origen, destino, costo, capacidad, activa
                        ),
                        "claves": [(a[0], a[1]) for a in lista],
                    }
                )
                continue
            dirs = {(a[0], a[1]) for a in lista}
            for origen, destino, costo, capacidad, activa in lista:
                curva = 34.0 if (destino, origen) in dirs else 0.0
                specs.append(
                    {
                        "origen": origen,
                        "destino": destino,
                        "costo": costo,
                        "capacidad": capacidad,
                        "activa": bool(activa),
                        "curva": curva,
                        "simetrica": False,
                        "sin_flechas": False,
                        "tooltip": _tooltip_dirigida(
                            origen, destino, costo, capacidad, activa
                        ),
                        "claves": [(origen, destino)],
                    }
                )
        return specs

    @staticmethod
    def _elegir_no_dirigida(lista):
        # Consistente con el MST: prefiere aristas activas y, entre ellas,
        # la de menor costo.
        activas = [a for a in lista if a[4]]
        candidatas = activas or lista
        mejor = candidatas[0]
        for arista in candidatas[1:]:
            try:
                if float(arista[2]) < float(mejor[2]) - 1e-12:
                    mejor = arista
            except (TypeError, ValueError):
                pass
        return mejor

    def _reconstruir_aristas(self, modo_geometria):
        for arista in list(self._aristas_items):
            if arista.scene() is self._escena:
                self._escena.removeItem(arista)
        for item in self._nodos_items.values():
            item.aristas = []
        self._aristas_items = []
        self._arista_dir = {}
        self._geometria_modo = modo_geometria

        for spec in self._construir_specs(modo_geometria):
            item_o = self._nodos_items.get(spec["origen"])
            item_d = self._nodos_items.get(spec["destino"])
            if item_o is None or item_d is None:
                continue
            arista = _AristaItem(
                item_o,
                item_d,
                spec["origen"],
                spec["destino"],
                spec["costo"],
                spec["capacidad"],
                spec["activa"],
                spec["curva"],
                simetrica=spec["simetrica"],
                sin_flechas=spec["sin_flechas"],
                tooltip=spec["tooltip"],
            )
            self._escena.addItem(arista)
            item_o.aristas.append(arista)
            if item_d is not item_o:
                item_d.aristas.append(arista)
            self._aristas_items.append(arista)
            for clave_dir in spec["claves"]:
                self._arista_dir[clave_dir] = arista

        if self._nodos_items:
            rect = self._escena.itemsBoundingRect()
            if not rect.isNull():
                self._escena.setSceneRect(rect.adjusted(-45, -45, 45, 45))
        self._aplicar_opciones()

    def _asegurar_geometria(self, modo_geometria):
        if self._geometria_modo != modo_geometria:
            self._reconstruir_aristas(modo_geometria)

    def _al_cambiar_modo_aristas(self, *_):
        self._modo_aristas = self.combo_aristas.currentData() or "automatico"
        if not self._nodos_items:
            return
        ultimo = self._ultimo_resaltado
        objetivo = (
            "mst"
            if ultimo is not None and ultimo[0] == "pintar_mst"
            else self._modo_aristas
        )
        self._reconstruir_aristas(objetivo)
        if ultimo is None:
            return
        nombre, args, kwargs = ultimo
        try:
            getattr(self, nombre)(*args, **kwargs)
        except Exception:
            self.limpiar_resaltado()

    def _preparar_opciones(self):
        for chk in (self.chk_costos, self.chk_capacidades, self.chk_inactivas):
            chk.blockSignals(True)
        self.chk_costos.setChecked(not self._modo_rapido)
        self.chk_capacidades.setChecked(False)
        self.chk_inactivas.setChecked(True)
        self.chk_costos.setEnabled(not self._modo_rapido)
        self.chk_capacidades.setEnabled(not self._modo_rapido)
        self.chk_inactivas.setEnabled(True)
        for chk in (self.chk_costos, self.chk_capacidades, self.chk_inactivas):
            chk.blockSignals(False)
        self._aplicar_opciones()

    def _aplicar_opciones(self, *_):
        if not self._aristas_items:
            return
        mostrar_costos = (not self._modo_rapido) and self.chk_costos.isChecked()
        mostrar_capacidades = (
            not self._modo_rapido
        ) and self.chk_capacidades.isChecked()
        mostrar_inactivas = self.chk_inactivas.isChecked()
        mostrar_flechas = not self._modo_rapido
        for arista in self._aristas_items:
            arista.configurar_visibilidad(
                mostrar_costos,
                mostrar_capacidades,
                mostrar_inactivas,
                mostrar_flechas,
            )

    # ---------- Ajuste, reorganización y exportación ----------
    def ajustar_a_ventana(self):
        if not self._nodos_items:
            return
        rect = self._escena.sceneRect()
        if rect.isEmpty():
            return
        self.resetTransform()
        self.fitInView(rect, Qt.AspectRatioMode.KeepAspectRatio)
        self._ajuste_pendiente = False

    def _ajustar_si_pendiente(self):
        if self._ajuste_pendiente:
            self._ajuste_pendiente = False
            self.ajustar_a_ventana()

    def reorganizar(self):
        if self._grafo is None or not self._nodos_items:
            return
        posiciones = calcular_posiciones(self._grafo, ancho=1000, alto=700)
        for nodo, item in self._nodos_items.items():
            if nodo in posiciones:
                x, y = posiciones[nodo]
                item.setPos(float(x), float(y))
        for arista in self._aristas_items:
            arista.actualizar_geometria()
        rect = self._escena.itemsBoundingRect()
        if not rect.isNull():
            self._escena.setSceneRect(rect.adjusted(-45, -45, 45, 45))
        self.ajustar_a_ventana()

    def exportar_png(self, ruta):
        if not ruta or not self._nodos_items:
            return False
        rect = self._escena.sceneRect()
        if rect.width() <= 0 or rect.height() <= 0:
            return False
        escala = min(2.0, 1800.0 / max(rect.width(), rect.height()))
        ancho = max(1, int(round(rect.width() * escala)))
        alto = max(1, int(round(rect.height() * escala)))
        imagen = QImage(ancho, alto, QImage.Format.Format_ARGB32)
        imagen.fill(_FONDO)
        pintor = QPainter(imagen)
        pintor.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pintor.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        self._escena.render(
            pintor,
            QRectF(0, 0, ancho, alto),
            rect,
            Qt.AspectRatioMode.KeepAspectRatio,
        )
        pintor.end()
        return imagen.save(str(ruta), "PNG")

    def _al_exportar_png(self):
        ruta, _ = QFileDialog.getSaveFileName(
            self, "Exportar grafo como PNG", "grafo.png", "Imagen PNG (*.png)"
        )
        if not ruta:
            return
        if not ruta.lower().endswith(".png"):
            ruta += ".png"
        self.exportar_png(ruta)

    # ---------- Resaltados ----------
    def _limpiar_estados(self):
        for item in self._nodos_items.values():
            item.reiniciar_estado()
        for arista in self._aristas_items:
            arista.aplicar_estilo("base")
        self._lbl_mst.hide()
        self._leyenda.setText(_LEYENDA_TIPOS)
        self._leyenda.adjustSize()
        if self._nodos_items:
            self._reubicar_overlays()

    def limpiar_resaltado(self):
        self._ultimo_resaltado = None
        self._asegurar_geometria(self._modo_aristas)
        self._limpiar_estados()
        self._aplicar_opciones()

    def _marcar_arista(self, origen, destino, estilo):
        arista = self._arista_dir.get((origen, destino))
        if arista is not None and arista.scene() is self._escena:
            arista.aplicar_estilo(estilo)

    def resaltar_ruta(self, nodos):
        ruta = list(nodos or [])
        self._ultimo_resaltado = ("resaltar_ruta", (ruta,), {})
        self._asegurar_geometria(self._modo_aristas)
        self._limpiar_estados()
        for i, nodo in enumerate(ruta):
            item = self._nodos_items.get(nodo)
            if item is not None:
                item.resaltado = True
                item.en_ruta = True
                item.marca_origen = i == 0
                item.marca_destino = len(ruta) > 1 and i == len(ruta) - 1
                item.update()
            if i > 0:
                self._marcar_arista(ruta[i - 1], nodo, "ruta")
        self._aplicar_opciones()

    def resaltar_aristas(self, aristas):
        aristas = list(aristas or [])
        self._ultimo_resaltado = ("resaltar_aristas", (aristas,), {})
        self._asegurar_geometria(self._modo_aristas)
        self._limpiar_estados()
        for arista in aristas:
            if len(arista) >= 2:
                self._marcar_arista(arista[0], arista[1], "resaltada")
        self._aplicar_opciones()

    def pintar_recorrido_bfs(self, origen, destino, recorrido, ruta):
        recorrido = dict(recorrido or {})
        ruta = list(ruta or [])
        self._ultimo_resaltado = (
            "pintar_recorrido_bfs",
            (origen, destino, recorrido, ruta),
            {},
        )
        self._asegurar_geometria(self._modo_aristas)
        self._limpiar_estados()
        max_nivel = 0
        for datos in recorrido.values():
            try:
                max_nivel = max(max_nivel, int(datos[1]))
            except (TypeError, ValueError, IndexError):
                pass

        for nodo, item in self._nodos_items.items():
            if nodo in recorrido:
                try:
                    nivel = int(recorrido[nodo][1])
                except (TypeError, ValueError, IndexError):
                    nivel = 0
                item.color_nivel = _color_nivel(nivel, max_nivel)
                item.insignia = str(nivel)
            else:
                item.atenuado = True
            item.update()

        for i, nodo in enumerate(ruta):
            item = self._nodos_items.get(nodo)
            if item is not None:
                item.en_ruta = True
                item.resaltado = True
                item.update()
            if i > 0:
                self._marcar_arista(ruta[i - 1], nodo, "ruta")

        if origen in self._nodos_items:
            self._nodos_items[origen].marca_origen = True
            self._nodos_items[origen].update()
        if destino in self._nodos_items:
            self._nodos_items[destino].marca_destino = True
            self._nodos_items[destino].update()
        self._aplicar_opciones()

    def pintar_recorrido_dfs(self, origen, orden, aristas_arbol):
        orden = dict(orden or {})
        arbol = list(aristas_arbol or [])
        self._ultimo_resaltado = (
            "pintar_recorrido_dfs",
            (origen, orden, arbol),
            {},
        )
        self._asegurar_geometria(self._modo_aristas)
        self._limpiar_estados()
        for nodo, item in self._nodos_items.items():
            if nodo in orden:
                item.insignia = str(orden[nodo])
            else:
                item.atenuado = True
            item.update()
        if origen in self._nodos_items:
            self._nodos_items[origen].marca_origen = True
            self._nodos_items[origen].update()

        for arista in arbol:
            if len(arista) < 2:
                continue
            self._marcar_arista(arista[0], arista[1], "dfs")
            if (arista[0], arista[1]) not in self._arista_dir:
                self._marcar_arista(arista[1], arista[0], "dfs")
        self._aplicar_opciones()

    def pintar_paso(self, paso):
        """Pinta una foto completa de BFS o DFS (colores, árbol e insignias)."""
        if not self._nodos_items:
            return
        self._ultimo_resaltado = None
        self._asegurar_geometria(self._modo_aristas)
        self._limpiar_estados()
        if not paso:
            self._aplicar_opciones()
            return

        colores = paso.get("color") or {}
        nivel = paso.get("nivel")
        tiempos = paso.get("tiempos")
        actual = paso.get("actual")
        es_ultimo = not any(color == "gris" for color in colores.values())

        for arista in self._aristas_items:
            arista.aplicar_estilo("paso_base")

        for nodo, item in self._nodos_items.items():
            estado = colores.get(nodo, "blanco")
            item.estado_paso = estado
            item.actual_paso = nodo == actual and not es_ultimo
            item.insignia = None
            item.insignia_paso = False
            if estado != "blanco":
                if isinstance(nivel, dict) and nodo in nivel:
                    item.insignia = str(nivel[nodo])
                elif isinstance(tiempos, dict) and nodo in tiempos:
                    datos = tiempos[nodo]
                    try:
                        d, f = datos
                        item.insignia = f"{d}/{f}" if f is not None else f"{d}/-"
                    except (TypeError, ValueError):
                        item.insignia = str(datos)
                item.insignia_paso = item.insignia is not None
            item.update()

        for arista in paso.get("aristas_arbol") or []:
            if len(arista) < 2:
                continue
            self._marcar_arista(arista[0], arista[1], "arbol")
            if (arista[0], arista[1]) not in self._arista_dir:
                self._marcar_arista(arista[1], arista[0], "arbol")

        ruta = paso.get("ruta") or []
        for i, nodo in enumerate(ruta):
            item = self._nodos_items.get(nodo)
            if item is not None:
                item.en_ruta = True
                item.ruta_paso = True
                item.update()
            if i > 0:
                self._marcar_arista(ruta[i - 1], nodo, "ruta_paso")

        self._aplicar_opciones()
        self._leyenda.setText(_LEYENDA_PASOS)
        self._leyenda.adjustSize()
        self._reubicar_overlays()

    def _costo_entre_par(self, u, v):
        if self._grafo is None:
            return 0.0
        arista = self._grafo.arista(u, v)
        if arista is None:
            arista = self._grafo.arista(v, u)
        if arista is None:
            return 0.0
        try:
            return float(arista[2])
        except (TypeError, ValueError, IndexError):
            return 0.0

    def pintar_mst(self, aristas, rechazadas=None, ocultar_resto=False):
        if not self._nodos_items:
            return
        aristas = list(aristas or [])
        rechazadas = list(rechazadas or [])
        self._ultimo_resaltado = (
            "pintar_mst",
            (aristas, rechazadas, ocultar_resto),
            {},
        )
        self._asegurar_geometria("mst")
        self._limpiar_estados()
        pares_mst = set()
        pares_rechazados = set()
        total = 0.0

        for arista in aristas:
            if len(arista) < 2:
                continue
            u, v = arista[0], arista[1]
            pares_mst.add(_clave_par(u, v))
            if len(arista) >= 3:
                try:
                    total += float(arista[2])
                except (TypeError, ValueError):
                    total += self._costo_entre_par(u, v)
            else:
                total += self._costo_entre_par(u, v)

        for arista in rechazadas:
            if len(arista) >= 2:
                pares_rechazados.add(_clave_par(arista[0], arista[1]))

        for arista in self._aristas_items:
            if arista.clave in pares_mst:
                arista.aplicar_estilo("mst")
            elif ocultar_resto:
                arista.aplicar_estilo("oculta")
            elif arista.clave in pares_rechazados:
                arista.aplicar_estilo("rechazada")
            else:
                arista.aplicar_estilo("atenuada")

        self._aplicar_opciones()
        self._lbl_mst.setText(f"MST: costo total {_formatear_numero(total)}")
        self._lbl_mst.adjustSize()
        self._reubicar_overlays()
        self._lbl_mst.show()
        self._lbl_mst.raise_()

    # ---------- Fondo ----------
    def drawBackground(self, painter, rect):
        painter.fillRect(rect, _FONDO)
        escala = abs(self.transform().m11()) or 1.0
        paso = 40.0
        while paso * escala < 18.0:
            paso *= 2.0
        while paso * escala > 80.0 and paso > 5.0:
            paso /= 2.0
        painter.setPen(QPen(_CUADRICULA, 0))
        x = math.floor(rect.left() / paso) * paso
        while x < rect.right():
            painter.drawLine(QPointF(x, rect.top()), QPointF(x, rect.bottom()))
            x += paso
        y = math.floor(rect.top() / paso) * paso
        while y < rect.bottom():
            painter.drawLine(QPointF(rect.left(), y), QPointF(rect.right(), y))
            y += paso

    # ---------- Interacción ----------
    def wheelEvent(self, event):
        if not self._nodos_items:
            return super().wheelEvent(event)
        delta = event.angleDelta().y()
        if delta == 0:
            return super().wheelEvent(event)
        factor = 1.15 if delta > 0 else 1.0 / 1.15
        actual = self.transform().m11()
        nueva = actual * factor
        if nueva < 0.08 or nueva > 16.0:
            event.accept()
            return
        self._ajuste_pendiente = False
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.scale(factor, factor)
        event.accept()

    def mousePressEvent(self, event):
        if event.button() in (
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.MiddleButton,
        ):
            item = self.itemAt(event.position().toPoint())
            if not isinstance(item, _NodoItem):
                self._ajuste_pendiente = False
                self._arrastrando_vista = True
                self._ultimo_pan = event.globalPosition().toPoint()
                self.viewport().setCursor(Qt.CursorShape.ClosedHandCursor)
                event.accept()
                return
            self._ajuste_pendiente = False
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._arrastrando_vista and self._ultimo_pan is not None:
            actual = event.globalPosition().toPoint()
            delta = actual - self._ultimo_pan
            self._ultimo_pan = actual
            barra_h = self.horizontalScrollBar()
            barra_v = self.verticalScrollBar()
            barra_h.setValue(barra_h.value() - delta.x())
            barra_v.setValue(barra_v.value() - delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self._arrastrando_vista and event.button() in (
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.MiddleButton,
        ):
            self._arrastrando_vista = False
            self._ultimo_pan = None
            self.viewport().unsetCursor()
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "_barra"):
            self._reubicar_overlays()
        if self._ajuste_pendiente:
            QTimer.singleShot(0, self._ajustar_si_pendiente)

    def showEvent(self, event):
        super().showEvent(event)
        if hasattr(self, "_barra"):
            self._reubicar_overlays()
        if self._ajuste_pendiente:
            QTimer.singleShot(0, self._ajustar_si_pendiente)
