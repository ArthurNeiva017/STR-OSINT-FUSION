"""
modules/mailaccess.py — Adaptador para MailAccess.

MailAccess é uma plataforma OSINT auto-hospedável para investigar e-mails.

GitHub: https://github.com/KatrielMoses/MailAccess
Licença: MIT
Instalação: pip install mailaccess

Comandos confirmados na documentação oficial:
  mailaccess investigate <email> [--format jsonl] [-o <output>]
  mailaccess harvest-emails --domain <domain> [--export <file>]

Saídas suportadas: JSONL (--format jsonl), PDF (-o report.pdf)
API keys opcionais: HIBP_API_KEY (para verificação de breaches)
"""

from __future__ import annotations

from pathlib import Path

from core.exceptions import ValidationError
from modules.base_tool import BaseTool


class MailAccessTool(BaseTool):
    """Adaptador para o MailAccess (investigação de e-mail)."""

    @property
    def tool_id(self) -> str:
        return "mailaccess"

    @property
    def name(self) -> str:
        return "MailAccess"

    def build_command(
        self,
        target: str,
        target_type: str,
        output_dir: Path,
    ) -> list[str]:
        """
        Constrói o comando do MailAccess.

        Args:
            target: Endereço de e-mail a investigar.
            target_type: Deve ser 'email'.
            output_dir: Diretório de saída.

        Returns:
            Comando como lista de strings.

        Raises:
            ValidationError: Se target_type não for 'email'.
        """
        if target_type != "email":
            raise ValidationError(
                f"MailAccess suporta apenas alvos do tipo 'email', recebeu: {target_type!r}"
            )

        output_file = output_dir / "mailaccess_results.jsonl"

        # Comando confirmado na documentação oficial do MailAccess
        command = [
            "mailaccess",
            "investigate",
            target,
            "--format", "jsonl",
            "-o", str(output_file),
        ]

        return command
