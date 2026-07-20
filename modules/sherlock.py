"""
modules/sherlock.py — Adaptador para Sherlock.

Sherlock é uma ferramenta de busca de usernames em redes sociais.

GitHub: https://github.com/sherlock-project/sherlock
Licença: MIT
Instalação: pip install sherlock-project

Comandos confirmados na documentação oficial:
  sherlock <username> [--output <file>] [--csv] [--timeout <secs>]

Saídas suportadas: TXT (padrão), CSV (--csv)
"""

from __future__ import annotations

from pathlib import Path

from core.exceptions import ValidationError
from modules.base_tool import BaseTool


class SherlockTool(BaseTool):
    """Adaptador para o Sherlock (busca de username)."""

    @property
    def tool_id(self) -> str:
        return "sherlock"

    @property
    def name(self) -> str:
        return "Sherlock"

    def build_command(
        self,
        target: str,
        target_type: str,
        output_dir: Path,
    ) -> list[str]:
        """
        Constrói o comando do Sherlock.

        Args:
            target: Username a ser pesquisado.
            target_type: Deve ser 'username'.
            output_dir: Diretório de saída.

        Returns:
            Comando como lista de strings.

        Raises:
            ValidationError: Se target_type não for 'username'.
        """
        if target_type != "username":
            raise ValidationError(
                f"Sherlock suporta apenas alvos do tipo 'username', recebeu: {target_type!r}"
            )

        output_file = output_dir / "sherlock_results.txt"
        csv_output = output_dir / "sherlock_results"

        # Comando confirmado na documentação do Sherlock
        command = [
            "sherlock",
            target,
            "--output", str(output_file),
            "--csv",
            "--folderoutput", str(csv_output.parent),
        ]

        return command
