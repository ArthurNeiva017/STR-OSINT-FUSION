"""
core/validator.py — Validadores de alvos OSINT para o OSINT Fusion.

Cada validador:
  - Verifica o formato do alvo
  - Normaliza a entrada
  - Rejeita caracteres perigosos e tentativas de injeção
  - Nunca trata a entrada como executável ou caminho de arquivo

Uso::

    from core.validator import validate_target
    normalized = validate_target("example.com", "domain")
"""

from __future__ import annotations

import re
import unicodedata
from typing import Literal

from core.exceptions import (
    InvalidDomainError,
    InvalidEmailError,
    InvalidUsernameError,
    ValidationError,
)

# ── Constantes ────────────────────────────────────────────────────────────────

# Caracteres de shell que jamais devem aparecer em qualquer alvo
_SHELL_CHARS = set(r';&|`$(){}[]<>!#\\'  + '"' + "'")

# Comprimentos máximos
_MAX_EMAIL_LEN = 254  # RFC 5321
_MAX_USERNAME_LEN = 64
_MAX_DOMAIN_LEN = 253  # RFC 1035

# Regex para validação de e-mail (RFC 5322 simplificado)
_EMAIL_REGEX = re.compile(
    r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$"
)

# Regex para username: letras, números, underscores, hifens e pontos
_USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9._\-]{1,64}$")

# Regex para domínio (incluindo subdomínios)
_DOMAIN_REGEX = re.compile(
    r"^(?:[a-zA-Z0-9](?:[a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$"
)

# Prefixos de URL a remover
_URL_PREFIXES = ("https://", "http://", "www.")

TargetType = Literal["email", "username", "domain"]


# ── Funções auxiliares ────────────────────────────────────────────────────────

def _reject_shell_chars(value: str, context: str) -> None:
    """Lança ValidationError se caracteres de shell forem encontrados."""
    found = _SHELL_CHARS.intersection(set(value))
    if found:
        raise ValidationError(
            f"Caractere(s) não permitido(s) em {context}: {', '.join(sorted(found))}"
        )


def _normalize_unicode(value: str) -> str:
    """Normaliza o texto para NFC e remove caracteres de controle."""
    normalized = unicodedata.normalize("NFC", value)
    return "".join(ch for ch in normalized if not unicodedata.category(ch).startswith("C"))


def _strip_url_prefix(value: str) -> str:
    """Remove prefixos de URL e caminhos de um domínio."""
    for prefix in _URL_PREFIXES:
        if value.startswith(prefix):
            value = value[len(prefix):]
    # Remove caminhos: pega apenas o host
    value = value.split("/")[0]
    return value


# ── Validadores individuais ───────────────────────────────────────────────────

def validate_email(value: str) -> str:
    """
    Valida e normaliza um endereço de e-mail.

    Args:
        value: O endereço de e-mail a ser validado.

    Returns:
        O endereço normalizado (lowercase, sem espaços).

    Raises:
        InvalidEmailError: Se o endereço for inválido.
    """
    if not value or not isinstance(value, str):
        raise InvalidEmailError("E-mail não pode ser vazio.")

    value = value.strip().lower()
    value = _normalize_unicode(value)

    if len(value) > _MAX_EMAIL_LEN:
        raise InvalidEmailError(
            f"E-mail excede o comprimento máximo de {_MAX_EMAIL_LEN} caracteres."
        )

    _reject_shell_chars(value, "e-mail")

    if not _EMAIL_REGEX.match(value):
        raise InvalidEmailError(f"Formato de e-mail inválido: {value!r}")

    return value


def validate_username(value: str) -> str:
    """
    Valida e normaliza um username.

    Args:
        value: O username a ser validado.

    Returns:
        O username normalizado.

    Raises:
        InvalidUsernameError: Se o username for inválido.
    """
    if not value or not isinstance(value, str):
        raise InvalidUsernameError("Username não pode ser vazio.")

    value = value.strip()
    value = _normalize_unicode(value)

    if len(value) > _MAX_USERNAME_LEN:
        raise InvalidUsernameError(
            f"Username excede o comprimento máximo de {_MAX_USERNAME_LEN} caracteres."
        )

    # Rejeitar caracteres de shell e caminhos
    _reject_shell_chars(value, "username")

    if "/" in value or "\\" in value:
        raise InvalidUsernameError("Username não pode conter separadores de caminho.")

    if not _USERNAME_REGEX.match(value):
        raise InvalidUsernameError(
            f"Username contém caracteres não permitidos: {value!r}. "
            "Utilize apenas letras, números, '.', '-' e '_'."
        )

    return value


def validate_domain(value: str) -> str:
    """
    Valida e normaliza um domínio.

    Args:
        value: O domínio a ser validado (pode incluir protocolo ou caminho).

    Returns:
        O domínio normalizado (lowercase, sem protocolo ou caminho).

    Raises:
        InvalidDomainError: Se o domínio for inválido.
    """
    if not value or not isinstance(value, str):
        raise InvalidDomainError("Domínio não pode ser vazio.")

    value = value.strip().lower()
    value = _normalize_unicode(value)
    value = _strip_url_prefix(value)

    if len(value) > _MAX_DOMAIN_LEN:
        raise InvalidDomainError(
            f"Domínio excede o comprimento máximo de {_MAX_DOMAIN_LEN} caracteres."
        )

    _reject_shell_chars(value, "domínio")

    # Rejeitar endereços IP
    _ip_pattern = re.compile(
        r"^(\d{1,3}\.){3}\d{1,3}$"
    )
    if _ip_pattern.match(value):
        raise InvalidDomainError(
            "O campo domínio não aceita endereços IP. Informe um nome de domínio."
        )

    if not _DOMAIN_REGEX.match(value):
        raise InvalidDomainError(
            f"Formato de domínio inválido: {value!r}. "
            "Exemplo válido: example.com ou sub.example.com"
        )

    return value


# ── Dispatcher principal ──────────────────────────────────────────────────────

def validate_target(value: str, target_type: TargetType) -> str:
    """
    Valida o alvo de acordo com seu tipo e retorna o valor normalizado.

    Args:
        value: O alvo a ser validado.
        target_type: 'email', 'username' ou 'domain'.

    Returns:
        O valor normalizado e validado.

    Raises:
        ValidationError: Se o alvo for inválido.
        ValueError: Se o target_type for desconhecido.
    """
    if target_type == "email":
        return validate_email(value)
    elif target_type == "username":
        return validate_username(value)
    elif target_type == "domain":
        return validate_domain(value)
    else:
        raise ValueError(f"Tipo de alvo desconhecido: {target_type!r}")
