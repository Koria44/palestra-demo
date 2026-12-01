"""
Validadores de servidor para PALESTRA:
- RUT chileno (algoritmo Modulo 11)
- Telefono chileno obligatorio (solo numeros, formato +569XXXXXXXX o +562XXXXXXXX)
- Nombres, apellidos y textos alfabeticos (sin numeros ni simbolos)
- Correo electronico institucional estricto
- Politica de complejidad de contrasenas (minimo 12 caracteres)
"""
import re
from typing import Any
from django.core.exceptions import ValidationError
from django.core.validators import EmailValidator
from .campos import normalizar_rut


PATRON_SOLO_LETRAS = re.compile(r"^[A-Za-zÁÉÍÓÚáéíóúÜüÑñ\s'\-]+$")
PATRON_TELEFONO_CHILE = re.compile(r"^(?:\+?56)?([2-9]\d{8})$")
PATRON_CORREO_ESTRICTO = re.compile(
    r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)


def calcular_digito_verificador(cuerpo_rut: str) -> str:
    """Calcula el digito verificador de un RUT chileno mediante el algoritmo Modulo 11."""
    suma = 0
    multiplicador = 2
    for digito in reversed(cuerpo_rut):
        suma += int(digito) * multiplicador
        multiplicador = 2 if multiplicador == 7 else multiplicador + 1
    resto = 11 - (suma % 11)
    if resto == 11:
        return "0"
    if resto == 10:
        return "K"
    return str(resto)


def validar_rut_chileno(valor: str) -> str:
    """
    Valida que el RUT tenga formato correcto y que su digito verificador cumpla Modulo 11.
    Retorna el RUT normalizado si es valido o lanza ValidationError en espanol.
    """
    canonico = normalizar_rut(valor)
    if not re.match(r"^\d{7,8}-[\dK]$", canonico):
        raise ValidationError(
            "El formato del RUT no es válido. Ingrese un RUT chileno válido (ejemplo: 12.345.678-5).",
            code="rut_formato_invalido",
        )
    cuerpo, dv = canonico.split("-", 1)
    if int(cuerpo) < 1000000:
        raise ValidationError(
            "El número de RUT ingresado no se encuentra en un rango válido.",
            code="rut_rango_invalido",
        )
    dv_esperado = calcular_digito_verificador(cuerpo)
    if dv != dv_esperado:
        raise ValidationError(
            "El RUT ingresado no es válido (el dígito verificador no coincide).",
            code="rut_dv_invalido",
        )
    return canonico


def validar_telefono_chileno(valor: str) -> str:
    """
    Valida que el telefono sea obligatorio, contenga solo numeros (con prefijo +56 opcional)
    y cumpla el formato telefonico chileno de 9 digitos nacionales (+569XXXXXXXX o +562XXXXXXXX).
    Retorna el telefono normalizado en formato +56XXXXXXXXX.
    """
    if valor is None or str(valor).strip() == "":
        raise ValidationError(
            "El número de teléfono chileno es obligatorio (ejemplo: +56912345678).",
            code="telefono_obligatorio",
        )
    limpio = str(valor).strip().replace(" ", "")
    if re.search(r"[^\d+]", limpio):
        raise ValidationError(
            "El teléfono solo puede contener números y el prefijo +56 (ejemplo: +56912345678).",
            code="telefono_caracteres_invalidos",
        )
    coincidencia = PATRON_TELEFONO_CHILE.match(limpio)
    if not coincidencia:
        raise ValidationError(
            "Ingrese un teléfono chileno válido de 9 dígitos (ejemplo: +56912345678 o 912345678).",
            code="telefono_formato_chile_invalido",
        )
    numero_nacional = coincidencia.group(1)
    return f"+56{numero_nacional}"


def validar_solo_letras(valor: str, nombre_campo: str = "Este campo") -> str:
    """
    Valida que un campo de nombre, apellido o especialidad no contenga numeros ni
    caracteres especiales invalidos, admitiendo tildes, enes, espacios y guion/apostrofe.
    """
    limpio = re.sub(r"\s+", " ", str(valor or "")).strip()
    if len(limpio) < 2:
        raise ValidationError(
            f"{nombre_campo} debe contener al menos 2 letras.",
            code="texto_muy_corto",
        )
    if any(c.isdigit() for c in limpio):
        raise ValidationError(
            f"{nombre_campo} no puede contener números.",
            code="texto_con_numeros",
        )
    if not PATRON_SOLO_LETRAS.match(limpio):
        raise ValidationError(
            f"{nombre_campo} solo puede contener letras y espacios.",
            code="texto_caracteres_invalidos",
        )
    return limpio


def validar_correo_electronico(valor: str) -> str:
    """
    Valida estrictamente el formato de un correo electronico institucional (sin espacios,
    con dominio y extension TLD valida de al menos 2 letras) y lo normaliza a minusculas.
    """
    limpio = str(valor or "").strip().lower()
    if not limpio:
        raise ValidationError(
            "El correo institucional es obligatorio.",
            code="correo_obligatorio",
        )
    validador_django = EmailValidator(
        message="Ingrese un correo electrónico válido (ejemplo: nombre@institucion.cl)."
    )
    validador_django(limpio)
    if not PATRON_CORREO_ESTRICTO.match(limpio):
        raise ValidationError(
            "El formato del correo electrónico no es válido (ejemplo: usuario@institucion.cl).",
            code="correo_formato_invalido",
        )
    return limpio


class ValidadorComplejidadContrasena:
    """
    Valida que la contrasena cumpla con complejidad robusta y mensajes en espanol:
    - Al menos 12 caracteres
    - Al menos una letra mayuscula, una minuscula y un numero
    - Sin limite de caracteres especiales (compatible con gestores de contrasenas)
    """

    def validate(self, password: str, user: Any = None) -> None:
        if len(password) < 12:
            raise ValidationError(
                "La contraseña debe tener al menos 12 caracteres.",
                code="contrasena_muy_corta",
            )
        if not any(c.isupper() for c in password):
            raise ValidationError(
                "La contraseña debe incluir al menos una letra mayúscula.",
                code="contrasena_sin_mayuscula",
            )
        if not any(c.islower() for c in password):
            raise ValidationError(
                "La contraseña debe incluir al menos una letra minúscula.",
                code="contrasena_sin_minuscula",
            )
        if not any(c.isdigit() for c in password):
            raise ValidationError(
                "La contraseña debe incluir al menos un número.",
                code="contrasena_sin_numero",
            )

    def get_help_text(self) -> str:
        return (
            "Su contraseña debe contener al menos 12 caracteres, incluyendo "
            "mayúsculas, minúsculas y números. Se admiten todos los caracteres especiales."
        )
