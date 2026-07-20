"""
modules/__init__.py — Pacote de módulos das ferramentas OSINT.

Fornece get_tool_module() para obter o adaptador correto pelo ID da ferramenta.
"""

from __future__ import annotations

from core.exceptions import ToolNotFoundError
from modules.base_tool import BaseTool


def get_tool_module(tool_id: str) -> BaseTool:
    """
    Retorna a instância do adaptador para uma ferramenta pelo ID.

    Args:
        tool_id: Identificador da ferramenta (ex.: 'sherlock').

    Returns:
        Instância de BaseTool correspondente.

    Raises:
        ToolNotFoundError: Se o ID não tiver adaptador registrado.
    """
    from modules.sherlock import SherlockTool
    from modules.maigret import MaigretTool
    from modules.holehe import HoleheTool
    from modules.theharvester import TheHarvesterTool
    from modules.subfinder import SubfinderTool
    from modules.mailaccess import MailAccessTool
    from modules.mrholmes import MrHolmesTool

    _REGISTRY: dict[str, BaseTool] = {
        "sherlock": SherlockTool(),
        "maigret": MaigretTool(),
        "holehe": HoleheTool(),
        "theharvester": TheHarvesterTool(),
        "subfinder": SubfinderTool(),
        "mailaccess": MailAccessTool(),
        "mrholmes": MrHolmesTool(),
    }

    if tool_id not in _REGISTRY:
        raise ToolNotFoundError(f"Adaptador não encontrado para: {tool_id!r}")

    return _REGISTRY[tool_id]
