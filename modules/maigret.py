"""
modules/maigret.py — Adaptador para Maigret.

Maigret coleta informações de perfis por username em milhares de sites.

GitHub: https://github.com/soxoj/maigret
Licença: MIT
Instalação: pip install maigret

Comandos confirmados na documentação oficial:
  maigret <username> --json --folderoutput <dir>

Saídas suportadas: JSON, HTML, PDF (via flags)
"""

from __future__ import annotations

from pathlib import Path

from core.exceptions import ValidationError
from modules.base_tool import BaseTool


class MaigretTool(BaseTool):
    """Adaptador para o Maigret (busca de username avançada)."""

    @property
    def tool_id(self) -> str:
        return "maigret"

    @property
    def name(self) -> str:
        return "Maigret"

    def build_command(
        self,
        target: str,
        target_type: str,
        output_dir: Path,
    ) -> list[str]:
        """
        Constrói o comando do Maigret.

        Args:
            target: Username a ser pesquisado.
            target_type: Deve ser 'username'.
            output_dir: Diretório de saída para os relatórios JSON.

        Returns:
            Comando como lista de strings.

        Raises:
            ValidationError: Se target_type não for 'username'.
        """
        if target_type != "username":
            raise ValidationError(
                f"Maigret suporta apenas alvos do tipo 'username', recebeu: {target_type!r}"
            )

        # Comando confirmado na documentação do Maigret
        command = [
            "maigret",
            target,
            "--json",
            "--folderoutput", str(output_dir),
        ]

        return command
