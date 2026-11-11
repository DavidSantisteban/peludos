"""Validadores de campo compartidos entre schemas.

Reuso del patron que vivia inline en profesional.py: los esquemas con
nombres, telefonos y correos (profesional, gestor de veterinaria) usan
las mismas reglas de formato y longitud.
"""
from typing import Optional


def validar_y_formatear_nombre_completo(valor: str) -> str:
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede estar vacío ni contener solo espacios")
    if len(valor) > 100:
        raise ValueError("no puede superar los 100 caracteres")
    return valor.title()


def validar_telefono_opcional(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede ser una cadena vacía o solo espacios; omite el campo en su lugar")
    if len(valor) > 20:
        raise ValueError("no puede superar los 20 caracteres")
    return valor


def validar_email_opcional(valor: Optional[str]) -> Optional[str]:
    if valor is None:
        return valor
    valor = valor.strip()
    if not valor:
        raise ValueError("no puede ser una cadena vacía o solo espacios; omite el campo en su lugar")
    if len(valor) > 100:
        raise ValueError("no puede superar los 100 caracteres")
    return valor.lower()


def validar_contrasena_inicial(valor: str) -> str:
    """Contrasena inicial de cuentas creadas por el admin."""
    if len(valor) < 8:
        raise ValueError("debe tener al menos 8 caracteres")
    if len(valor) > 72:
        raise ValueError("no puede superar los 72 caracteres (limite de bcrypt)")
    return valor
