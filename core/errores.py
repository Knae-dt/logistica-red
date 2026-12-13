"""Excepciones propias del proyecto."""


class ErrorGrafo(Exception):
    """Clase base de los errores del grafo."""


class NodoDuplicadoError(ErrorGrafo):
    pass


class NodoInexistenteError(ErrorGrafo):
    pass


class AristaInvalidaError(ErrorGrafo):
    pass


class ErrorCarga(ErrorGrafo):
    """Errores al leer o validar los archivos de entrada."""