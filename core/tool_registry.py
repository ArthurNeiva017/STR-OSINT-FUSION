"""
core/tool_registry.py — Registro central de ferramentas OSINT.

Carrega os metadados de config/tools.json e verifica o status de instalação
de cada ferramenta consultando o sistema (shutil.which + subprocesso --version).

Nunca instala nem atualiza ferramentas automaticamente.
"""

from __future__ import annotations

import json
import logging
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from core.exceptions import ToolNotFoundError
from core.schemas import ToolInfo

logger = logging.getLogger(__name__)

_TOOLS_CONFIG = Path("config") / "tools.json"


class ToolRegistry:
    """
    Registro central de ferramentas OSINT.

    Carregado uma única vez na inicialização; as verificações de instalação
    podem ser re-executadas a qualquer momento via refresh().
    """

    def __init__(self) -> None:
        self._tools: dict[str, ToolInfo] = {}
        self._load_config()

    # ── Carregamento ──────────────────────────────────────────────────────────

    def _load_config(self) -> None:
        """Carrega a configuração de tools.json."""
        if not _TOOLS_CONFIG.exists():
            raise FileNotFoundError(f"Arquivo de configuração não encontrado: {_TOOLS_CONFIG}")

        with _TOOLS_CONFIG.open("r", encoding="utf-8") as f:
            raw = json.load(f)

        for tool_id, data in raw.get("tools", {}).items():
            data.setdefault("id", tool_id)
            data.setdefault("api_optional", False)
            data.setdefault("notes", None)
            self._tools[tool_id] = ToolInfo(**data)

        logger.debug("Registro carregado: %d ferramenta(s).", len(self._tools))

    # ── Verificação de Instalação ─────────────────────────────────────────────

    def check_installation(self, tool_id: str) -> tuple[bool, Optional[str], Optional[str]]:
        """
        Verifica se uma ferramenta está instalada.

        Args:
            tool_id: Identificador da ferramenta.

        Returns:
            (installed, version, executable_path)
        """
        tool = self.get(tool_id)

        executable_path = shutil.which(tool.executable)
        if not executable_path:
            return False, None, None

        # Tenta obter a versão com --version
        version = self._get_version(tool.executable, executable_path)
        return True, version, executable_path

    def _get_version(self, executable: str, path: str) -> Optional[str]:
        """Tenta obter a versão de um executável de forma segura."""
        try:
            result = subprocess.run(
                [path, "--version"],
                capture_output=True,
                text=True,
                timeout=10,
                shell=False,
            )
            output = (result.stdout or result.stderr or "").strip()
            # Retorna a primeira linha não vazia
            for line in output.splitlines():
                line = line.strip()
                if line:
                    return line[:128]  # Limita o tamanho
        except (subprocess.TimeoutExpired, FileNotFoundError, PermissionError):
            pass
        return None

    def refresh_all(self) -> None:
        """Atualiza o status de instalação de todas as ferramentas."""
        for tool_id, tool in self._tools.items():
            installed, version, path = self.check_installation(tool_id)
            tool.installed = installed
            tool.version = version
            tool.executable_path = path
        logger.info("Status das ferramentas atualizado.")

    # ── Acesso ────────────────────────────────────────────────────────────────

    def get(self, tool_id: str) -> ToolInfo:
        """
        Retorna uma ferramenta pelo ID.

        Raises:
            ToolNotFoundError: Se o ID não existir no registro.
        """
        if tool_id not in self._tools:
            raise ToolNotFoundError(f"Ferramenta não encontrada no registro: {tool_id!r}")
        return self._tools[tool_id]

    def all(self) -> list[ToolInfo]:
        """Retorna todas as ferramentas registradas."""
        return list(self._tools.values())

    def enabled(self) -> list[ToolInfo]:
        """Retorna apenas ferramentas habilitadas."""
        return [t for t in self._tools.values() if t.enabled]

    def for_target_type(self, target_type: str) -> list[ToolInfo]:
        """
        Retorna ferramentas compatíveis com um tipo de alvo.

        Args:
            target_type: 'email', 'username' ou 'domain'.
        """
        return [
            t for t in self._tools.values()
            if t.enabled and target_type in t.supported_targets
        ]

    def is_installed(self, tool_id: str) -> bool:
        """Retorna True se a ferramenta estiver instalada (cache)."""
        tool = self.get(tool_id)
        return tool.installed

    def set_enabled(self, tool_id: str, enabled: bool) -> None:
        """Habilita ou desabilita uma ferramenta no registro (em memória)."""
        tool = self.get(tool_id)
        tool.enabled = enabled
        logger.info("Ferramenta %r: enabled=%s", tool_id, enabled)

    def ids(self) -> list[str]:
        """Retorna a lista de IDs registrados."""
        return list(self._tools.keys())


# Instância global (inicializada na primeira importação)
_registry: Optional[ToolRegistry] = None


def get_registry() -> ToolRegistry:
    """Retorna a instância global do registro (singleton)."""
    global _registry
    if _registry is None:
        _registry = ToolRegistry()
    return _registry
