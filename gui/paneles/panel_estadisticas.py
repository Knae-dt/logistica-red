"""Panel de estadísticas de la red: tabla de métricas e histograma de grados."""

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import (
    QComboBox, QGroupBox, QHBoxLayout, QHeaderView, QLabel, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

from core.errores import ErrorGrafo
from core.estadisticas import distribucion


def _fmt(valor):
    if valor is None:
        return "—"
    if isinstance(valor, float):
        return f"{valor:.2f}"
    return str(valor)


class PanelEstadisticas(QWidget):
    def __init__(self, servicio, parent=None):
        super().__init__(parent)
        self.servicio = servicio
        self._stats = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        grupo_controles = QGroupBox("Histograma de grados")
        layout_controles = QHBoxLayout(grupo_controles)
        layout_controles.setContentsMargins(10, 10, 10, 10)
        layout_controles.setSpacing(8)
        layout_controles.addWidget(QLabel("Grado a graficar:"))
        self.combo = QComboBox()
        self.combo.addItem("Total", "total")
        self.combo.addItem("Entrada", "entrada")
        self.combo.addItem("Salida", "salida")
        self.combo.setToolTip("Tipo de grado cuya distribución se muestra")
        self.combo.currentIndexChanged.connect(self._graficar)
        layout_controles.addWidget(self.combo)
        layout_controles.addStretch()
        layout.addWidget(grupo_controles)

        self.lbl_resumen = QLabel("Resumen: —")
        self.lbl_resumen.setWordWrap(True)
        self.lbl_resumen.setProperty("rol", "resumen")
        layout.addWidget(self.lbl_resumen)

        self.tabla = QTableWidget(0, 2)
        self.tabla.setHorizontalHeaderLabels(["Métrica", "Valor"])
        self.tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.tabla.setAlternatingRowColors(True)
        self.tabla.verticalHeader().setVisible(False)
        self.tabla.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.tabla, stretch=3)

        self.figura = Figure(figsize=(5, 3))
        self.ax = self.figura.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.figura)
        layout.addWidget(self.canvas, stretch=4)

    def actualizar(self):
        """Se llama cada vez que se carga una red nueva."""
        try:
            self._stats = self.servicio.estadisticas()
        except ErrorGrafo:
            return
        self._llenar_tabla()
        self.lbl_resumen.setText(
            f"Nodos: {self._stats['nodos']} · "
            f"Aristas activas: {self._stats['aristas']} · "
            f"Densidad: {_fmt(self._stats['densidad'])}"
        )
        self._graficar()

    # ---------- Tabla ----------
    def _llenar_tabla(self):
        s = self._stats
        mayor = s["nodo_mayor_grado"]
        filas = [
            ("Nodos", s["nodos"]),
            ("Aristas activas", s["aristas"]),
            ("Densidad (aristas / posibles)", s["densidad"]),
            ("Grado promedio (entrada o salida)", s["grado_promedio"]["salida"]),
            ("Grado promedio (total)", s["grado_promedio"]["total"]),
            ("Nodo de mayor grado", f"{mayor[0]} ({mayor[1]})" if mayor else None),
            ("Nodos aislados", ", ".join(s["aislados"]) or "ninguno"),
            ("Costo mínimo", s["costo"]["min"]),
            ("Costo máximo", s["costo"]["max"]),
            ("Costo promedio", s["costo"]["promedio"]),
            ("Capacidad total", s["capacidad"]["total"]),
            ("Capacidad promedio", s["capacidad"]["promedio"]),
        ]
        for tipo, promedio in sorted(s["grado_promedio_por_tipo"].items()):
            filas.append((f"Grado promedio: {tipo}", promedio))

        self.tabla.setRowCount(len(filas))
        for i, (nombre, valor) in enumerate(filas):
            self.tabla.setItem(i, 0, QTableWidgetItem(nombre))
            self.tabla.setItem(i, 1, QTableWidgetItem(_fmt(valor)))

    # ---------- Histograma ----------
    def _graficar(self):
        if self._stats is None:
            return
        tipo = self.combo.currentData()
        dist = distribucion(self._stats["grados"][tipo])
        self.ax.clear()
        if dist:
            xs = [g for g, _ in dist]
            ys = [c for _, c in dist]
            self.ax.bar(xs, ys)
            if len(xs) <= 20:
                self.ax.set_xticks(xs)
        self.ax.set_xlabel(f"Grado de {self.combo.currentText().lower()}")
        self.ax.set_ylabel("Cantidad de nodos")
        self.ax.set_title("Distribución de grados")
        self.figura.tight_layout()
        self.canvas.draw_idle()