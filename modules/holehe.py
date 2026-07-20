"""
modules/holehe.py — Adaptador para Holehe.

Holehe verifica se um e-mail está cadastrado em mais de 120 plataformas.

GitHub: https://github.com/megadose/holehe
Licença: GPL-3.0
Instalação: pip install holehe

Comandos confirmados na documentação oficial:
  holehe <email> [--csv] [--only-used] [--timeout <secs>]

Saídas suportadas: Terminal colorido, CSV (--csv)
"""

from __future__ import annotations

from pathlib import Path

from core.exceptions import ValidationError
from modules.base_tool import BaseTool


class HoleheTool(BaseTool):
    """Adaptador para o Holehe (verificação de e-mail em plataformas)."""

    @property
    def tool_id(self) -> str:
        return "holehe"

    @property
    def name(self) -> str:
        return "Holehe"

    def build_command(
        self,
        target: str,
        target_type: str,
        output_dir: Path,
    ) -> list[str]:
        """
        Constrói o comando do Holehe.

        Args:
            target: Endereço de e-mail a ser verificado.
            target_type: Deve ser 'email'.
            output_dir: Diretório de saída.

        Returns:
            Comando como lista de strings.

        Raises:
            ValidationError: Se target_type não for 'email'.
        """
        if target_type != "email":
            raise ValidationError(
                f"Holehe suporta apenas alvos do tipo 'email', recebeu: {target_type!r}"
            )

        # Comando confirmado na documentação do Holehe
        command = [
            "holehe",
            target,
            "--csv",
            "--only-used",
        ]

        return command
