"""
core/security.py — Verificações de segurança do OSINT Fusion.

Responsabilidades:
  - Detectar execução como root
  - Verificar permissões de diretórios
  - Sanitizar nomes de arquivos
  - Gerenciar aceitação dos termos de uso
  - Validar caminhos contra path traversal
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
from pathlib import Path

from core.exceptions import PathTraversalError, RootExecutionError, SecurityError

logger = logging.getLogger(__name__)

# Arquivo de controle da aceitação dos termos
_CONSENT_FILE = Path(".consent_accepted")

# Caracteres proibidos em nomes de arquivo
_UNSAFE_FILENAME_CHARS = re.compile(r'[^\w\-_\.]')


# ── Verificação de Root ───────────────────────────────────────────────────────

def check_not_root() -> None:
    """
    Verifica que o processo não está sendo executado como root.

    Raises:
        RootExecutionError: Se o usuário for root (UID 0).
    """
    try:
        if os.getuid() == 0:
            raise RootExecutionError(
                "\n[ALERTA DE SEGURANÇA] O OSINT Fusion não deve ser executado como root.\n"
                "Execute com um usuário comum para evitar riscos de segurança.\n"
                "Se precisar de permissões específicas, conceda-as manualmente ao usuário."
            )
    except AttributeError:
        # os.getuid() não disponível no Windows — apenas emite aviso
        logger.debug("Verificação de root ignorada (não-Linux).")


# ── Termos de Uso ─────────────────────────────────────────────────────────────

def has_accepted_terms() -> bool:
    """Retorna True se o usuário já aceitou os termos de uso."""
    return _CONSENT_FILE.exists()


def save_consent() -> None:
    """Salva localmente a confirmação de aceite dos termos de uso."""
    _CONSENT_FILE.write_text("accepted", encoding="utf-8")
    logger.info("Aceite dos termos de uso registrado.")


LEGAL_NOTICE = """
╔══════════════════════════════════════════════════════════════════════╗
║                        AVISO LEGAL — OSINT FUSION                    ║
╠══════════════════════════════════════════════════════════════════════╣
║                                                                      ║
║  O OSINT Fusion deve ser utilizado somente em:                       ║
║                                                                      ║
║    • Investigações autorizadas                                       ║
║    • Fontes de informação públicas                                   ║
║    • Ambientes próprios ou controlados                               ║
║    • Atividades acadêmicas ou de pesquisa legítimas                  ║
║                                                                      ║
║  O usuário é integralmente responsável pelo cumprimento das leis,    ║
║  termos de serviço e políticas aplicáveis às fontes consultadas.     ║
║                                                                      ║
║  O uso indevido desta ferramenta pode constituir crime.              ║
║                                                                      ║
╚══════════════════════════════════════════════════════════════════════╝
"""


# ── Nomes de Arquivo Seguros ──────────────────────────────────────────────────

def safe_filename(name: str, max_length: int = 128) -> str:
    """
    Sanitiza um nome de arquivo removendo caracteres perigosos.

    Args:
        name: Nome original do arquivo.
        max_length: Comprimento máximo permitido.

    Returns:
        Nome de arquivo sanitizado.
    """
    # Substitui caracteres não-seguros por underscores
    sanitized = _UNSAFE_FILENAME_CHARS.sub("_", name)
    # Remove pontos iniciais (arquivos ocultos não intencionais)
    sanitized = sanitized.lstrip(".")
    # Limita o comprimento
    sanitized = sanitized[:max_length]
    if not sanitized:
        sanitized = "arquivo"
    return sanitized


# ── Path Traversal ────────────────────────────────────────────────────────────

def validate_safe_path(path: Path, base_dir: Path) -> Path:
    """
    Verifica que o caminho resolvido está dentro do diretório base permitido.

    Args:
        path: Caminho a ser verificado.
        base_dir: Diretório base permitido.

    Returns:
        O caminho resolvido se for seguro.

    Raises:
        PathTraversalError: Se o caminho estiver fora do diretório base.
    """
    try:
        resolved = path.resolve()
        base_resolved = base_dir.resolve()
        resolved.relative_to(base_resolved)
        return resolved
    except ValueError:
        raise PathTraversalError(
            f"Tentativa de path traversal detectada: {path!r} não está dentro de {base_dir!r}"
        )


# ── Hash de Arquivo ───────────────────────────────────────────────────────────

def sha256_file(path: Path) -> str:
    """
    Calcula o SHA-256 de um arquivo.

    Args:
        path: Caminho do arquivo.

    Returns:
        Hash hexadecimal do arquivo.
    """
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ── Verificação de Permissões de Diretório ────────────────────────────────────

def ensure_writable_dir(path: Path) -> None:
    """
    Garante que o diretório existe e é gravável.

    Args:
        path: Caminho do diretório.

    Raises:
        SecurityError: Se o diretório não for gravável.
    """
    path.mkdir(parents=True, exist_ok=True)
    if not os.access(path, os.W_OK):
        raise SecurityError(f"Diretório sem permissão de escrita: {path}")
