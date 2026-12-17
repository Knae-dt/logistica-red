"""Utilidad para publicar mensajes en la barra de estado de la ventana."""


def anunciar_estado(widget, mensaje, duracion=6000):
    """Muestra un mensaje en la barra de estado; nunca lanza excepciones."""
    try:
        ventana = widget.window()
        barra = ventana.statusBar() if hasattr(ventana, "statusBar") else None
        if barra is not None and hasattr(barra, "showMessage"):
            barra.showMessage(str(mensaje), duracion)
    except Exception:
        pass
