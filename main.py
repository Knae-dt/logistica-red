import sys

from PySide6.QtWidgets import QApplication

from gui.estilos import aplicar_estilo
from gui.ventana_principal import VentanaPrincipal
from services.red_service import RedService


def main():
    app = QApplication(sys.argv)
    aplicar_estilo(app)
    ventana = VentanaPrincipal(RedService())
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()