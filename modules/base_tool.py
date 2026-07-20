"""
modules/base_tool.py — Classe base abstrata para todos os adaptadores de ferramentas.

Todo adaptador deve:
  1. Herdar de BaseTool
  2. Implementar build_command()
  3. Nunca usar shell=True
  4. Nunca inventar argumentos não documentados
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class BaseTool(ABC):
    """
    Classe base abstrata para adaptadores de ferramentas OSINT.

    O adaptador é responsável apenas por construir o comando seguro.
    A execução, captura de saída e persistência são gerenciadas pelo ToolRunner.
    """

    @property
    @abstractmethod
    def tool_id(self) -> str:
        """Identificador único da ferramenta (ex.: 'sherlock')."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Nome de exibição da ferramenta."""

    @abstractmethod
    def build_command(
        self,
        target: str,
        target_type: str,
        output_dir: Path,
    ) -> list[str]:
        """
        Constrói o comando de execução como lista de strings.

        Args:
            target: Alvo validado e normalizado.
            target_type: 'email', 'username' ou 'domain'.
            output_dir: Diretório onde os arquivos de saída serão gravados.

        Returns:
            Lista de strings representando o comando (sem shell=True).

        Raises:
            ToolNotImplementedError: Se a ferramenta não suportar automação CLI.
            ValidationError: Se o tipo de alvo não for compatível.
        """

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.tool_id!r}>"
