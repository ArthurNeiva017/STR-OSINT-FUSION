"""
modules/subfinder.py — Adaptador para Subfinder.

Subfinder descobre subdomínios de forma passiva usando fontes públicas.

GitHub: https://github.com/projectdiscovery/subfinder
Licença: MIT
Instalação: go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
           (ou baixar binário na página de releases)

Comandos confirmados na documentação oficial:
  subfinder -d <domain> [-oJ] [-o <output_file>] [-silent] [-all]

Saídas suportadas: JSONL (-oJ), TXT (padrão)
API keys opcionais: ~/.config/subfinder/provider-config.yaml
"""

from __future__ import annotations

from pathlib import Path

from core.exceptions import ValidationError
from modules.base_tool import BaseTool


class SubfinderTool(BaseTool):
    """Adaptador para o Subfinder (descoberta passiva de subdomínios)."""

    @property
    def tool_id(self) -> str:
        return "subfinder"

    @property
    def name(self) -> str:
        return "Subfinder"

    def build_command(
        self,
        target: str,
        target_type: str,
        output_dir: Path,
    ) -> list[str]:
        """
        Constrói o comando do Subfinder.

        Args:
            target: Domínio a ser analisado.
            target_type: Deve ser 'domain'.
            output_dir: Diretório de saída.

        Returns:
            Comando como lista de strings.

        Raises:
            ValidationError: Se target_type não for 'domain'.
        """
        if target_type != "domain":
            raise ValidationError(
                f"Subfinder suporta apenas alvos do tipo 'domain', recebeu: {target_type!r}"
            )

        output_file = output_dir / "subfinder_results.json"

        # Comando confirmado na documentação do Subfinder (ProjectDiscovery)
        command = [
            "subfinder",
            "-d", target,
            "-oJ",
            "-o", str(output_file),
            "-silent",
        ]

        return command
