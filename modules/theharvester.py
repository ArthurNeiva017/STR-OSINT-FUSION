"""
modules/theharvester.py — Adaptador para theHarvester.

theHarvester coleta e-mails, subdomínios, hosts e IPs de fontes públicas.

GitHub: https://github.com/laramies/theHarvester
Licença: GPL-2.0
Instalação: pip install theHarvester  (ou apt install theharvester no Kali)

Comandos confirmados na documentação oficial:
  theHarvester -d <domain> -b <source> [-f <output_file>] [-l <limit>]

Saídas suportadas: JSON (com -f), XML, HTML, terminal
Fontes disponíveis: google, bing, crtsh, baidu, duckduckgo, all (etc.)
"""

from __future__ import annotations

from pathlib import Path

from core.exceptions import ValidationError
from modules.base_tool import BaseTool


class TheHarvesterTool(BaseTool):
    """Adaptador para theHarvester (coleta de domínio e e-mail)."""

    @property
    def tool_id(self) -> str:
        return "theharvester"

    @property
    def name(self) -> str:
        return "theHarvester"

    def build_command(
        self,
        target: str,
        target_type: str,
        output_dir: Path,
    ) -> list[str]:
        """
        Constrói o comando do theHarvester.

        Args:
            target: Domínio a pesquisar (suporta 'domain' e 'email').
            target_type: 'domain' ou 'email'.
            output_dir: Diretório de saída para os arquivos JSON/XML.

        Returns:
            Comando como lista de strings.

        Raises:
            ValidationError: Se target_type não for suportado.
        """
        if target_type not in ("domain", "email"):
            raise ValidationError(
                f"theHarvester suporta 'domain' e 'email', recebeu: {target_type!r}"
            )

        # Para e-mail, extrair o domínio
        search_target = target
        if target_type == "email" and "@" in target:
            search_target = target.split("@")[1]

        output_file = output_dir / "theharvester_results"

        # Comando confirmado na documentação do theHarvester
        command = [
            "theHarvester",
            "-d", search_target,
            "-b", "google,bing,crtsh,duckduckgo",
            "-f", str(output_file),
        ]

        return command
