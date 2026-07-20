"""
modules/mrholmes.py — Adaptador para Mr.Holmes.

Mr.Holmes é uma ferramenta OSINT com interface de menu interativo.

GitHub: https://github.com/Lucksi/Mr.Holmes
Licença: GPL-3.0
Instalação: git clone https://github.com/Lucksi/Mr.Holmes && cd Mr.Holmes && bash install.sh

IMPORTANTE — AUTOMAÇÃO NÃO SUPORTADA:
===========================================
Mr.Holmes utiliza uma interface de menu interativo (stdin) e NÃO expõe
argumentos de linha de comando documentados que permitam automação via
subprocess de forma não-interativa.

A documentação oficial e o código-fonte do repositório confirmam que a
ferramenta é iniciada com:
    sudo python3 MrHolmes.py

E apresenta um menu numerado no terminal, esperando entrada do usuário.
Não foram encontrados argumentos CLI documentados para execução não-interativa.

Por este motivo, este adaptador lança NotImplementedError conforme exigido
pela especificação do OSINT Fusion.

Para usar Mr.Holmes, execute manualmente:
    cd /caminho/para/Mr.Holmes
    sudo python3 MrHolmes.py

Referência: https://github.com/Lucksi/Mr.Holmes
"""

from __future__ import annotations

from pathlib import Path

from core.exceptions import ToolNotImplementedError
from modules.base_tool import BaseTool


class MrHolmesTool(BaseTool):
    """
    Adaptador para Mr.Holmes.

    Esta ferramenta NÃO suporta execução automatizada via subprocess
    porque utiliza uma interface interativa de menu sem argumentos CLI
    documentados para execução não-interativa.
    """

    @property
    def tool_id(self) -> str:
        return "mrholmes"

    @property
    def name(self) -> str:
        return "Mr.Holmes"

    def build_command(
        self,
        target: str,
        target_type: str,
        output_dir: Path,
    ) -> list[str]:
        """
        Lança NotImplementedError porque Mr.Holmes não suporta automação CLI.

        Mr.Holmes opera via menu interativo sem argumentos de linha de comando
        documentados. Consulte o repositório oficial para uso manual:
        https://github.com/Lucksi/Mr.Holmes

        Raises:
            ToolNotImplementedError: Sempre, pois a automação não é suportada.
        """
        raise ToolNotImplementedError(
            "Mr.Holmes não suporta execução automatizada via subprocess.\n"
            "A ferramenta utiliza uma interface de menu interativo sem argumentos\n"
            "CLI documentados para automação.\n\n"
            "Para usar Mr.Holmes, execute manualmente:\n"
            "  cd /caminho/para/Mr.Holmes\n"
            "  sudo python3 MrHolmes.py\n\n"
            "Referência: https://github.com/Lucksi/Mr.Holmes"
        )

    @property
    def manual_instructions(self) -> str:
        """Retorna instruções para uso manual da ferramenta."""
        return (
            "Mr.Holmes requer execução manual:\n"
            "1. Clone o repositório: git clone https://github.com/Lucksi/Mr.Holmes\n"
            "2. Instale: cd Mr.Holmes && bash install.sh\n"
            "3. Execute: sudo python3 MrHolmes.py\n"
            "4. Siga o menu interativo."
        )
