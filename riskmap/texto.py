"""Limpieza y comparación de textos de los reportes (encabezados, nombres, celdas)."""

import re
import unicodedata


def limpiar(valor):
    """Texto sin espacios repetidos ni en los bordes; None queda como ''."""
    return "" if valor is None else re.sub(r"\s+", " ", str(valor)).strip()


def normalizar(valor):
    """Texto limpio, sin tildes y en minúsculas, para comparar: ' Código ' → 'codigo'."""
    texto = unicodedata.normalize("NFD", limpiar(valor))
    return "".join(c for c in texto if unicodedata.category(c) != "Mn").casefold()


def palabras_ordenadas(nombre):
    """Palabras del nombre normalizado y ordenadas: 'PÉREZ ANA' y 'Ana Perez' dan lo mismo."""
    return sorted(normalizar(nombre).split())
