"""Pruebas de los estilos globales, la ventana y los paneles en modo offscreen."""

import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtWidgets import QApplication

from gui.estilos import aplicar_estilo
from gui.ventana_principal import VentanaPrincipal
from gui.vista_grafo import VistaGrafo
from services.red_service import RedService

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    return app


@pytest.fixture
def qapp_estilizada(qapp):
    qss_previo = qapp.styleSheet()
    fuente_previa = qapp.font()
    aplicar_estilo(qapp)
    yield qapp
    qapp.setStyleSheet(qss_previo)
    qapp.setFont(fuente_previa)


def test_aplicar_estilo_no_lanza_y_define_paleta(qapp_estilizada):
    qapp = qapp_estilizada
    aplicar_estilo(qapp)
    qss = qapp.styleSheet()
    assert qss
    assert qapp.font().pointSize() == 10
    for token in (
        "#1F4E79",
        "#F5F7FA",
        "#D0D7DE",
        "#1B1F24",
        "QTabWidget",
        "QPushButton",
        "QTableWidget",
        "QComboBox",
        "QSpinBox",
        "QCheckBox",
        "QGroupBox",
        "QSplitter",
        "QToolTip",
    ):
        assert token in qss


def test_ventana_principal_se_construye_con_cabecera(qapp_estilizada):
    qapp = qapp_estilizada
    ventana = VentanaPrincipal(RedService())
    ventana.show()
    qapp.processEvents()
    try:
        assert ventana.lbl_titulo_app.text() == "Optimizador de Red Logística"
        assert ventana.lbl_subtitulo_app.text() == "Distribución urbana · EDA II"
        cabecera = ventana.lbl_titulo_app.parentWidget()
        assert cabecera.objectName() == "cabeceraApp"
        assert cabecera.maximumHeight() <= 56
        assert ventana.statusBar().currentMessage() == "Carga una red para comenzar"
    finally:
        ventana.close()


def test_cargar_base_habilita_y_muestra_paneles_y_tarjetas(qapp_estilizada):
    qapp = qapp_estilizada
    servicio = RedService()
    ventana = VentanaPrincipal(servicio)
    ventana.show()
    qapp.processEvents()
    try:
        ventana.panel_carga._cargar_ejemplo()
        qapp.processEvents()

        assert servicio.hay_red()
        assert ventana.tabs.count() == 5
        for i in range(ventana.tabs.count()):
            assert ventana.tabs.isTabEnabled(i)
            ventana.tabs.setCurrentIndex(i)
            qapp.processEvents()
            panel = ventana.tabs.widget(i)
            assert panel.isVisible()
            assert panel.isVisibleTo(ventana)

        assert ventana.panel_carga.tarjeta_nodos.text() == "7"
        assert ventana.panel_carga.tarjeta_aristas.text() == "10"
        assert ventana.panel_carga.tarjeta_aristas_activas.text() == "9 activas"
        assert ventana.panel_carga.tarjeta_bodegas.text() == "2"
        assert ventana.panel_carga.tarjeta_centros.text() == "2"
        assert ventana.panel_carga.tarjeta_puntos.text() == "3"
        assert "Red cargada: 7 nodos, 10 aristas" in (
            ventana.statusBar().currentMessage()
        )
        panel_estadisticas = ventana.tabs.widget(4)
        assert "Nodos: 7" in panel_estadisticas.lbl_resumen.text()
    finally:
        ventana.close()


def test_bfs_y_dfs_actualizan_barra_de_estado(qapp_estilizada):
    qapp = qapp_estilizada
    ventana = VentanaPrincipal(RedService())
    ventana.show()
    qapp.processEvents()
    try:
        ventana.panel_carga._cargar_ejemplo()
        qapp.processEvents()

        panel_bfs = ventana.tabs.widget(1)
        panel_dfs = ventana.tabs.widget(2)

        ventana.tabs.setCurrentWidget(panel_bfs)
        panel_bfs.combo_origen.setCurrentText("B01")
        panel_bfs.combo_destino.setCurrentText("P01")
        panel_bfs.btn_ejecutar.click()
        qapp.processEvents()
        assert "BFS ejecutado" in ventana.statusBar().currentMessage()

        ventana.tabs.setCurrentWidget(panel_dfs)
        panel_dfs.combo_origen.setCurrentText("B01")
        panel_dfs.btn_ejecutar.click()
        qapp.processEvents()
        assert "DFS ejecutado" in ventana.statusBar().currentMessage()
    finally:
        ventana.close()


def test_vista_grafo_con_estilos_de_overlays(qapp_estilizada):
    vista = VistaGrafo()
    try:
        assert "border-radius" in vista._leyenda.styleSheet()
        assert "border-radius" in vista._lbl_mst.styleSheet()
        for boton in (
            vista.btn_reorganizar,
            vista.btn_ajustar,
            vista.btn_exportar,
        ):
            assert boton.property("boton") == "compacto"
    finally:
        vista.close()
