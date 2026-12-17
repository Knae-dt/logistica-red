"""Estilos globales (QSS) de la aplicación."""

from PySide6.QtGui import QFont

_QSS = """
QWidget {
    color: #1B1F24;
}
QMainWindow, QDialog {
    background-color: #F5F7FA;
}
QFrame#cabeceraApp {
    background-color: #1F4E79;
    border: none;
    border-radius: 0px;
}
QLabel#tituloApp {
    color: #FFFFFF;
    font-size: 16pt;
    font-weight: 700;
}
QLabel#subtituloApp {
    color: #D6E4F0;
    font-size: 10pt;
}
QTabWidget::pane {
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    background-color: #FFFFFF;
    top: -1px;
}
QTabBar::tab {
    background-color: #E9EEF5;
    color: #1B1F24;
    border: 1px solid #D0D7DE;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 7px 14px;
    margin-right: 2px;
}
QTabBar::tab:hover {
    background-color: #F2F6FA;
    color: #1F4E79;
}
QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #1F4E79;
    font-weight: 700;
    border-bottom: 3px solid #1F4E79;
}
QTabBar::tab:disabled {
    color: #8A94A0;
    background-color: #F1F4F8;
}
QPushButton {
    background-color: #FFFFFF;
    color: #1B1F24;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    padding: 6px 14px;
    min-height: 20px;
}
QPushButton:hover {
    background-color: #EAF1F8;
    border-color: #1F4E79;
}
QPushButton:pressed {
    background-color: #D8E4F0;
    border-color: #1F4E79;
}
QPushButton:disabled {
    background-color: #EEF1F4;
    color: #8A94A0;
    border-color: #DDE2E8;
}
QPushButton[boton="primario"] {
    background-color: #1F4E79;
    color: #FFFFFF;
    border: 1px solid #1F4E79;
    font-weight: 600;
}
QPushButton[boton="primario"]:hover {
    background-color: #2A6296;
    border-color: #2A6296;
}
QPushButton[boton="primario"]:pressed {
    background-color: #173D5F;
    border-color: #173D5F;
}
QPushButton[boton="primario"]:disabled {
    background-color: #B8C7D6;
    color: #EEF1F4;
    border-color: #B8C7D6;
}
QPushButton[boton="compacto"] {
    padding: 3px 10px;
    min-height: 18px;
    font-size: 9pt;
}
QTableWidget {
    background-color: #FFFFFF;
    alternate-background-color: #F2F6FA;
    gridline-color: #E2E8F0;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    selection-background-color: #D6E6F5;
    selection-color: #1B1F24;
}
QHeaderView::section {
    background-color: #1F4E79;
    color: #FFFFFF;
    font-weight: 700;
    padding: 6px 8px;
    border: none;
    border-right: 1px solid #2E628F;
}
QTableCornerButton::section {
    background-color: #1F4E79;
    border: none;
}
QComboBox, QSpinBox, QLineEdit {
    background-color: #FFFFFF;
    color: #1B1F24;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    padding: 4px 8px;
    min-height: 22px;
}
QComboBox:hover, QSpinBox:hover, QLineEdit:hover,
QComboBox:focus, QSpinBox:focus, QLineEdit:focus {
    border-color: #1F4E79;
}
QComboBox:disabled, QSpinBox:disabled, QLineEdit:disabled {
    background-color: #EEF1F4;
    color: #8A94A0;
}
QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    border: 1px solid #D0D7DE;
    selection-background-color: #D6E6F5;
    selection-color: #1B1F24;
    outline: 0;
}
QTextEdit {
    background-color: #FFFFFF;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    selection-background-color: #D6E6F5;
    selection-color: #1B1F24;
}
QCheckBox {
    spacing: 6px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #D0D7DE;
    border-radius: 3px;
    background-color: #FFFFFF;
}
QCheckBox::indicator:hover {
    border-color: #1F4E79;
}
QCheckBox::indicator:checked {
    background-color: #1F4E79;
    border-color: #1F4E79;
}
QCheckBox::indicator:disabled {
    background-color: #EEF1F4;
    border-color: #DDE2E8;
}
QGroupBox {
    background-color: #FFFFFF;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    margin-top: 12px;
    padding-top: 8px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0px 4px;
    color: #1F4E79;
    font-weight: 700;
}
QSplitter::handle {
    background-color: #DCE3EA;
}
QSplitter::handle:horizontal {
    width: 5px;
}
QSplitter::handle:vertical {
    height: 5px;
}
QSplitter::handle:hover {
    background-color: #1F4E79;
}
QToolTip {
    background-color: #1F4E79;
    color: #FFFFFF;
    border: 1px solid #173D5F;
    border-radius: 6px;
    padding: 4px 8px;
}
QStatusBar {
    background-color: #E9EEF5;
    border-top: 1px solid #D0D7DE;
    color: #1B1F24;
}
QLabel[rol="resumen"] {
    background-color: #EAF1F8;
    color: #1F4E79;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
    padding: 6px 10px;
    font-weight: 600;
}
QFrame[tarjeta="true"] {
    background-color: #FFFFFF;
    border: 1px solid #D0D7DE;
    border-radius: 6px;
}
QLabel[tarjeta_valor="true"] {
    color: #1F4E79;
    font-size: 16pt;
    font-weight: 700;
}
QLabel[tarjeta_titulo="true"] {
    color: #5A6672;
}
QLabel[tarjeta_secundario="true"] {
    color: #5A6672;
    font-size: 9pt;
}
"""


def aplicar_estilo(app):
    """Aplica la fuente base y la hoja de estilos global a la aplicación."""
    if app is None:
        return
    fuente = QFont("Sans Serif")
    fuente.setPointSize(10)
    app.setFont(fuente)
    app.setStyleSheet(_QSS)
