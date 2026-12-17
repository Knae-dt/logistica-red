"""Panel para cargar la red desde CSV o JSON y mostrar su resumen."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFileDialog, QFormLayout, QFrame, QGroupBox, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from core.errores import ErrorGrafo

RAIZ = Path(__file__).resolve().parents[2]      # carpeta raíz del proyecto
CARPETA_DATOS = RAIZ / "data"
CARPETA_BASE = CARPETA_DATOS / "base"


class PanelCarga(QWidget):
    red_cargada = Signal()      # se emite cuando una red se cargó con éxito

    def __init__(self, servicio, parent=None):
        super().__init__(parent)
        self.servicio = servicio
        self._construir_ui()

    # ---------- Construcción de la interfaz ----------
    def _construir_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)
        layout.addWidget(self._grupo_csv())
        layout.addWidget(self._grupo_json())

        btn_ejemplo = QPushButton("Cargar red de ejemplo (data/base)")
        btn_ejemplo.setProperty("boton", "primario")
        btn_ejemplo.setToolTip("Cargar la red de ejemplo ubicada en data/base")
        btn_ejemplo.clicked.connect(self._cargar_ejemplo)
        layout.addWidget(btn_ejemplo)

        layout.addWidget(self._panel_tarjetas())
        layout.addWidget(self._grupo_resumen())
        layout.addStretch()

    def _grupo_csv(self):
        grupo = QGroupBox("Cargar desde CSV")
        layout = QVBoxLayout(grupo)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        self.txt_nodos = QLineEdit()
        self.txt_aristas = QLineEdit()
        self.txt_nodos.setToolTip("Ruta del archivo nodos.csv")
        self.txt_aristas.setToolTip("Ruta del archivo aristas.csv")
        for caja in (self.txt_nodos, self.txt_aristas):
            caja.setReadOnly(True)

        layout.addLayout(self._fila(
            "nodos.csv:", self.txt_nodos,
            lambda: self._elegir_archivo(self.txt_nodos, "Seleccionar nodos.csv",
                                         "Archivos CSV (*.csv);;Todos los archivos (*)")))
        layout.addLayout(self._fila(
            "aristas.csv:", self.txt_aristas,
            lambda: self._elegir_archivo(self.txt_aristas, "Seleccionar aristas.csv",
                                         "Archivos CSV (*.csv);;Todos los archivos (*)")))

        btn = QPushButton("Cargar CSV")
        btn.setProperty("boton", "primario")
        btn.setToolTip("Cargar la red desde los archivos CSV seleccionados")
        btn.clicked.connect(self._cargar_csv)
        layout.addWidget(btn)
        return grupo

    def _grupo_json(self):
        grupo = QGroupBox("Cargar desde JSON")
        layout = QVBoxLayout(grupo)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)

        self.txt_json = QLineEdit()
        self.txt_json.setReadOnly(True)
        self.txt_json.setToolTip("Ruta del archivo red.json")
        layout.addLayout(self._fila(
            "red.json:", self.txt_json,
            lambda: self._elegir_archivo(self.txt_json, "Seleccionar archivo JSON",
                                         "Archivos JSON (*.json);;Todos los archivos (*)")))

        btn = QPushButton("Cargar JSON")
        btn.setProperty("boton", "primario")
        btn.setToolTip("Cargar la red desde el archivo JSON seleccionado")
        btn.clicked.connect(self._cargar_json)
        layout.addWidget(btn)
        return grupo

    def _panel_tarjetas(self):
        panel = QWidget()
        fila = QHBoxLayout(panel)
        fila.setContentsMargins(0, 0, 0, 0)
        fila.setSpacing(8)
        self.tarjeta_nodos, _ = self._crear_tarjeta(
            fila, "Nodos", "Cantidad total de nodos de la red")
        self.tarjeta_aristas, self.tarjeta_aristas_activas = self._crear_tarjeta(
            fila, "Aristas (total)", "Cantidad total de aristas de la red",
            con_secundario=True)
        self.tarjeta_bodegas, _ = self._crear_tarjeta(
            fila, "Bodegas", "Nodos de tipo bodega")
        self.tarjeta_centros, _ = self._crear_tarjeta(
            fila, "Centros", "Nodos de tipo centro")
        self.tarjeta_puntos, _ = self._crear_tarjeta(
            fila, "Puntos de entrega", "Nodos de tipo punto de entrega")
        return panel

    def _crear_tarjeta(self, fila, titulo, tooltip, con_secundario=False):
        tarjeta = QFrame()
        tarjeta.setProperty("tarjeta", "true")
        tarjeta.setToolTip(tooltip)
        tarjeta.setMinimumHeight(72)
        caja = QVBoxLayout(tarjeta)
        caja.setContentsMargins(10, 8, 10, 8)
        caja.setSpacing(2)

        valor = QLabel("—")
        valor.setProperty("tarjeta_valor", "true")
        valor.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caja.addWidget(valor)

        etiqueta = QLabel(titulo)
        etiqueta.setProperty("tarjeta_titulo", "true")
        etiqueta.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caja.addWidget(etiqueta)

        secundario = None
        if con_secundario:
            secundario = QLabel("")
            secundario.setProperty("tarjeta_secundario", "true")
            secundario.setAlignment(Qt.AlignmentFlag.AlignCenter)
            secundario.setVisible(False)
            caja.addWidget(secundario)

        fila.addWidget(tarjeta, stretch=1)
        return valor, secundario

    def _grupo_resumen(self):
        grupo = QGroupBox("Resumen de la red")
        form = QFormLayout(grupo)
        form.setContentsMargins(10, 10, 10, 10)

        self.lbl_nodos = QLabel("—")
        self.lbl_aristas = QLabel("—")
        self.lbl_activas = QLabel("—")
        self.lbl_tipos = QLabel("—")
        self.lbl_sin_aristas = QLabel("—")
        self.lbl_sin_aristas.setWordWrap(True)

        form.addRow("Nodos:", self.lbl_nodos)
        form.addRow("Aristas:", self.lbl_aristas)
        form.addRow("Aristas activas:", self.lbl_activas)
        form.addRow("Nodos por tipo:", self.lbl_tipos)
        form.addRow("Nodos sin aristas:", self.lbl_sin_aristas)
        return grupo

    def _fila(self, etiqueta, caja, accion):
        fila = QHBoxLayout()
        fila.addWidget(QLabel(etiqueta))
        fila.addWidget(caja, stretch=1)
        boton = QPushButton("Examinar...")
        boton.setToolTip(f"Seleccionar el archivo {etiqueta.rstrip(':')}")
        boton.clicked.connect(accion)
        fila.addWidget(boton)
        return fila

    # ---------- Acciones ----------
    def _carpeta_inicial(self):
        for carpeta in (CARPETA_BASE, CARPETA_DATOS):
            if carpeta.exists():
                return str(carpeta)
        return str(Path.home())

    def _elegir_archivo(self, caja, titulo, filtro):
        ruta, _ = QFileDialog.getOpenFileName(self, titulo, self._carpeta_inicial(), filtro)
        if ruta:
            caja.setText(ruta)

    def _cargar_csv(self):
        nodos, aristas = self.txt_nodos.text(), self.txt_aristas.text()
        if not nodos or not aristas:
            QMessageBox.warning(self, "Faltan archivos",
                                "Selecciona nodos.csv y aristas.csv antes de cargar.")
            return
        self._ejecutar_carga(lambda: self.servicio.cargar_csv(nodos, aristas))

    def _cargar_json(self):
        ruta = self.txt_json.text()
        if not ruta:
            QMessageBox.warning(self, "Falta el archivo", "Selecciona un archivo JSON.")
            return
        self._ejecutar_carga(lambda: self.servicio.cargar_json(ruta))

    def _cargar_ejemplo(self):
        if not CARPETA_BASE.exists():
            QMessageBox.warning(self, "No encontrado", f"No existe la carpeta {CARPETA_BASE}")
            return
        self._ejecutar_carga(lambda: self.servicio.cargar_carpeta(str(CARPETA_BASE)))

    def _ejecutar_carga(self, accion):
        try:
            resumen = accion()
        except ErrorGrafo as e:
            QMessageBox.critical(self, "No se pudo cargar la red", str(e))
            return
        self._mostrar_resumen(resumen)
        self.red_cargada.emit()

    def _mostrar_resumen(self, r):
        self.lbl_nodos.setText(str(r["nodos"]))
        self.lbl_aristas.setText(str(r["aristas"]))
        self.lbl_activas.setText(str(r["aristas_activas"]))
        tipos = ", ".join(f"{t}: {n}" for t, n in sorted(r["nodos_por_tipo"].items()))
        self.lbl_tipos.setText(tipos or "—")
        self.lbl_sin_aristas.setText(", ".join(r["nodos_sin_aristas"]) or "ninguno")

        self.tarjeta_nodos.setText(str(r["nodos"]))
        self.tarjeta_aristas.setText(str(r["aristas"]))
        activas = r.get("aristas_activas")
        if activas is not None:
            self.tarjeta_aristas_activas.setText(f"{activas} activas")
            self.tarjeta_aristas_activas.setVisible(True)
        por_tipo = r.get("nodos_por_tipo", {})
        self.tarjeta_bodegas.setText(str(por_tipo.get("bodega", 0)))
        self.tarjeta_centros.setText(str(por_tipo.get("centro", 0)))
        self.tarjeta_puntos.setText(str(por_tipo.get("punto_entrega", 0)))