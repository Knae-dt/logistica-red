"""Helper compartido para añadir la fila y columna de totales Σ a matrices."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QTableWidgetItem

FONDO_TOTAL = QColor("#E3EDF7")
FONDO_TOTAL_GENERAL = QColor("#C9DDF0")


def _crear_item_total(texto, general=False):
    item = QTableWidgetItem(str(texto))
    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
    fuente = item.font()
    fuente.setBold(True)
    item.setFont(fuente)
    item.setBackground(FONDO_TOTAL_GENERAL if general else FONDO_TOTAL)
    item.setFlags(
        item.flags()
        & ~Qt.ItemFlag.ItemIsEditable
        & ~Qt.ItemFlag.ItemIsSelectable
    )
    return item


def agregar_totales(tabla, nodos, totales_fila, totales_columna, total_general):
    """Añade la fila/columna ``Σ`` y la esquina con el total general."""
    total = len(nodos)
    tabla.setRowCount(total + 1)
    tabla.setColumnCount(total + 1)
    tabla.setHorizontalHeaderLabels([str(nodo) for nodo in nodos] + ["Σ"])
    tabla.setVerticalHeaderLabels([str(nodo) for nodo in nodos] + ["Σ"])

    for i, valor in enumerate(totales_fila):
        tabla.setItem(i, total, _crear_item_total(valor))
    for j, valor in enumerate(totales_columna):
        tabla.setItem(total, j, _crear_item_total(valor))
    tabla.setItem(
        total, total, _crear_item_total(total_general, general=True)
    )
    tabla.setRowHeight(total, 32)
    tabla.setColumnWidth(total, 54)
